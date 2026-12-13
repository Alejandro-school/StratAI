const GlobalOffensive = require('globaloffensive');
const SteamUser = require('steam-user');
const { decodeSteamSharecode } = require('./steamSharecode');
const Language = require('globaloffensive/language.js');
const Protos = require('globaloffensive/protobufs/generated/_load.js');
const config = require('./config');
const { botPool } = require('./botPool');
const { normalizeGcDemoUrl, validateLegacyGcDemoUrl } = require('./demoDownload');
const { gcReplayEvidence } = require('./replayMembership');
const { redisClient } = require('./redisClient');

botPool.initialize();

const primaryBot = botPool.getPrimaryBot();
const client = primaryBot?.client || new SteamUser();
const csgo = primaryBot?.csgo || new GlobalOffensive(client);
const pendingRequests = new Map();
let listenerConfigured = false;

function cacheKey(matchId) {
  return `${config.pipelineNamespace}:demo-url:${matchId}`;
}

async function readCachedResult(matchId) {
  const cached = await redisClient.get(cacheKey(matchId));
  if (!cached) return null;
  try {
    const { demoUrl, alternateDemoUrls, legacyGcDemoUrls: _discard, ...metadata } = JSON.parse(cached);
    const alternatives = Array.isArray(alternateDemoUrls) ? alternateDemoUrls : [];
    const urls = selectDemoUrls([demoUrl, ...alternatives]);
    // Older cache entries only contain the rewritten HTTPS URL.
    if (urls) return { ...urls, ...metadata, nativeHttpsCount: metadata.nativeHttpsCount ?? null };
  } catch {
    // Discard malformed cached data and ask the GC for a fresh result.
  }
  await redisClient.del(cacheKey(matchId));
  return null;
}

async function cacheResult(matchId, result) {
  const { legacyGcDemoUrls: _discard, ...cacheable } = result;
  await redisClient.set(cacheKey(matchId), JSON.stringify(cacheable), {
    EX: config.ttl.demoUrl,
  });
}

function releaseBot(pending) {
  if (!pending.bot) return;
  pending.bot.activeRequests = Math.max(0, pending.bot.activeRequests - 1);
  pending.bot = null;
}

function finishRequest(pending, error, result) {
  if (pendingRequests.get(pending.matchId) !== pending) return;
  clearTimeout(pending.timeout);
  clearTimeout(pending.retryTimer);
  pendingRequests.delete(pending.matchId);
  releaseBot(pending);
  if (error) pending.reject(error);
  else pending.resolve(result);
}

function sendRequest(pending) {
  if (pendingRequests.get(pending.matchId) !== pending) return;
  const bot = botPool.getAvailableBot();
  if (!bot) {
    finishRequest(pending, new Error('No Steam GC session is available'));
    return;
  }
  pending.bot = bot;
  bot.activeRequests += 1;
  try {
    bot.csgo._send(
      Language.MatchListRequestFullGameInfo,
      Protos.CMsgGCCStrike15_v2_MatchListRequestFullGameInfo,
      {
        matchid: pending.decoded.matchId,
        outcomeid: pending.decoded.outcomeId,
        token: pending.decoded.token,
      },
    );
  } catch (error) {
    finishRequest(pending, error);
  }
}

function selectDemoUrls(values, freshGc = false) {
  const nativeHttps = [];
  const upgradedHttps = [];
  const literalLegacy = new Set();
  for (const value of values) {
    if (typeof value !== 'string') continue;
    try {
      const source = new URL(value);
      const url = normalizeGcDemoUrl(source.href);
      const candidates = source.protocol === 'https:' ? nativeHttps : upgradedHttps;
      candidates.push(url.href);
      if (freshGc && source.protocol === 'http:') {
        literalLegacy.add(validateLegacyGcDemoUrl(value).href);
      }
    } catch {
      // Non-URL map names and unapproved hosts are not downloadable demos.
    }
  }
  const [demoUrl, ...alternateDemoUrls] = new Set([...nativeHttps, ...upgradedHttps]);
  if (!demoUrl) return null;
  const result = { demoUrl, nativeHttpsCount: new Set(nativeHttps).size };
  if (alternateDemoUrls.length) result.alternateDemoUrls = alternateDemoUrls;
  if (!nativeHttps.length && literalLegacy.size) result.legacyGcDemoUrls = [...literalLegacy];
  return result;
}

function findDemoUrl(rounds) {
  return selectDemoUrls((rounds || []).map(round => round?.map))?.demoUrl ?? null;
}

function configureMatchListeners() {
  if (listenerConfigured) return;
  listenerConfigured = true;

  const onMatchList = (bot, matches) => {
    for (const match of matches || []) {
      const matchId = match.matchid?.toString();
      const pending = pendingRequests.get(matchId);
      if (!pending || pending.bot !== bot) continue;

      const rounds = match.roundstatsall || [];
      const matchTime = match.matchtime || 0;
      const metadata = {
        matchID: matchId,
        replayEvidence: gcReplayEvidence(match),
        matchDate: matchTime > 0 ? new Date(matchTime * 1000).toISOString() : '',
      };
      if (pending.rosterOnly) {
        finishRequest(pending, null, metadata);
        continue;
      }
      const urls = selectDemoUrls([...rounds.map(round => round?.map), match.roundstats_legacy?.map], true);
      if (!urls) {
        if (pending.retries < pending.maxRetries) {
          pending.retries += 1;
          releaseBot(pending);
          clearTimeout(pending.retryTimer);
          pending.retryTimer = setTimeout(() => sendRequest(pending), 1000);
        } else {
          const error = new Error('Steam GC did not return a demo URL');
          error.pipelineCode = 'demo_url_unavailable';
          finishRequest(pending, error);
        }
        continue;
      }

      const lastRound = rounds.at(-1) || match.roundstats_legacy;
      const result = {
        ...urls,
        ...metadata,
        matchDuration: lastRound?.match_duration || 0,
        matchTime,
        mapName: lastRound?.reservation?.game_map_key || '',
      };
      cacheResult(matchId, result).catch(() => {});
      finishRequest(pending, null, result);
    }
  };

  for (const bot of botPool.bots) {
    bot.csgo.on('matchList', matches => onMatchList(bot, matches));
  }
}

async function requestFullGameInfo(sharecode, maxRetries, forceRefresh, rosterOnly) {
  configureMatchListeners();
  const decoded = decodeSteamSharecode(sharecode);
  if (!decoded) throw new Error('Invalid Steam match share code');
  const matchId = decoded.matchId;
  if (!rosterOnly) {
    if (forceRefresh) await redisClient.del(cacheKey(matchId));
    const cached = forceRefresh ? null : await readCachedResult(matchId);
    if (cached) return cached;
  }
  const existing = pendingRequests.get(matchId);
  if (existing) {
    if (existing.rosterOnly === rosterOnly && existing.decoded.outcomeId === decoded.outcomeId &&
        existing.decoded.token === decoded.token) return existing.promise;
    // The GC response correlates by match ID. Serialize different requests for that match.
    await existing.promise.catch(() => {});
    return requestFullGameInfo(sharecode, maxRetries, forceRefresh, rosterOnly);
  }

  let resolvePromise;
  let rejectPromise;
  const promise = new Promise((resolve, reject) => {
    resolvePromise = resolve;
    rejectPromise = reject;
  });
  const pending = {
    matchId, rosterOnly,
    decoded,
    maxRetries,
    retries: 0,
    promise,
    resolve: resolvePromise,
    reject: rejectPromise,
    bot: null,
  };
  pending.timeout = setTimeout(() => {
    finishRequest(pending, new Error(`Steam GC timed out for match ${matchId}`));
  }, 30000);
  pendingRequests.set(matchId, pending);
  sendRequest(pending);
  return promise;
}

function resolveSharecode(sharecode, maxRetries = 2, forceRefresh = false) {
  return requestFullGameInfo(sharecode, maxRetries, forceRefresh, false);
}

function resolveReplayRoster(sharecode) {
  return requestFullGameInfo(sharecode, 0, true, true);
}

async function iniciarSesionSteam() {
  if (botPool.bots.length === 0) {
    throw new Error('No Steam bot credentials are configured');
  }
  await botPool.loginAll();
}

module.exports = {
  botPool,
  client,
  csgo,
  findDemoUrl,
  iniciarSesionSteam,
  resolveSharecode,
  resolveReplayRoster,
};
