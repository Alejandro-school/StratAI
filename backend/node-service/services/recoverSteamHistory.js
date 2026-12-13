const crypto = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');
const { STEAM_SHARECODE, decodeSteamSharecode } = require('./steamSharecode');
const config = require('./config');
const { validateExistingDemo } = require('./demoDownload');
const { findArchivedSteamImports, findLegacySteamImports, matchesArchivedRoster } = require('./legacySteamImports');
const { log } = require('./logger');
const { redisClient } = require('./redisClient');
const { verifyReplayMembership } = require('./replayMembership');
const { isValidSteamId } = require('./steamId');
const { getSteamImport, getLegacyDemoStamp, recordSteamImport } = require('./steamImportStore');

const DATA_ROOT = path.resolve(__dirname, '../../data');
const legacyScans = new Map();
const hash = text => crypto.createHash('sha256').update(text).digest('hex');
const ARCHIVE_RETRY_MS = [60 * 60 * 1000, 24 * 60 * 60 * 1000];

async function localFile(filename) {
  try {
    if (path.relative(filename, await fs.realpath(filename)) !== '') return null;
    const stat = await fs.stat(filename);
    return stat.isFile() ? stat : null;
  } catch (error) {
    if (error.code === 'ENOENT') return null;
    throw error;
  }
}

async function findPrivateImport(steamId, sharecode, identity, root, resolve) {
  const raw = path.join(root, 'demos', 'http-' + identity + '.dem');
  if (!await localFile(raw)) return null;
  const sidecar = raw + '.sha256';
  const info = await localFile(sidecar);
  if (!info || info.size < 64 || info.size > 66) return null;
  const checksum = (await fs.readFile(sidecar, 'utf8')).trim();
  if (!/^[a-f0-9]{64}$/.test(checksum)) return null;
  const matchId = 'http-' + hash(identity + ':' + checksum).slice(0, 32);
  const exportsDir = path.join(root, 'exports');
  if (!await localFile(path.join(exportsDir, 'match_' + matchId, 'manifest.json'))) return null;
  const rawDemo = await validateExistingDemo(raw, true);
  if (rawDemo?.checksum !== checksum) return null;
  // Bypass cached rosters; the full game response must belong to this share code's match.
  const decoded = decodeSteamSharecode(sharecode);
  if (!decoded) return null;
  const gc = await resolve(sharecode);
  if (gc?.matchID?.toString() !== decoded.matchId) {
    throw new Error('Steam GC returned another match during local recovery');
  }
  await verifyReplayMembership({ steamId, matchId, checksum, evidence: gc.replayEvidence }, exportsDir);
  return { matchId, checksum, matchDate: gc.matchDate };
}

async function restoreReceipt(context, sharecode, receipt) {
  const { namespace, steamId, redis } = context;
  const identity = hash(steamId + ':' + sharecode);
  const account = namespace + ':user:' + steamId;
  const pipeline = account + ':pipeline';
  const processed = account + ':processed';
  const matchTime = Date.parse(receipt.matchDate);
  const [state, score] = await Promise.all([redis.hGet(pipeline, sharecode), redis.zScore(processed, receipt.matchId)]);
  if (state && score != null) {
    try {
      const current = JSON.parse(state);
      if (current?.stage === 'completed' && current.match_id === receipt.matchId && current.job_id === identity
          && (!Number.isFinite(matchTime) || matchTime === score)) return false;
    } catch (error) {
      if (!(error instanceof SyntaxError)) throw error;
    }
  }
  const now = new Date().toISOString();
  const completed = {
    sharecode, job_id: identity, match_id: receipt.matchId, stage: 'completed', progress: 100,
    timestamp: now, updated_at: now, ...(receipt.matchId.startsWith('http-') && { transport: 'http' }),
  };
  await redis.multi()
    .hSet(pipeline, sharecode, JSON.stringify(completed))
    .zAdd(processed, { score: Number.isFinite(matchTime) ? matchTime : (score ?? 0), value: receipt.matchId })
    .del(namespace + ':dashboard-stats:' + steamId)
    .exec();
  return true;
}

function existingOrRecord(context, sharecode, candidate) {
  const { namespace, steamId, dbPath } = context;
  const identity = hash(steamId + ':' + sharecode);
  const stored = getSteamImport(namespace, steamId, identity, dbPath);
  if (stored && (stored.matchId !== candidate.matchId || stored.checksum !== candidate.checksum)) return stored;
  recordSteamImport(namespace, { ...candidate, steamId, identity }, dbPath);
  return stored ? { ...stored, matchDate: stored.matchDate || candidate.matchDate } : candidate;
}

async function restoreLegacy(context, dataRoot, loadLegacy) {
  const { namespace, steamId, redis } = context;
  const marker = namespace + ':user:' + steamId + ':legacy-imports-v1';
  if (await redis.get(marker)) return 0;
  if (legacyScans.has(marker)) {
    await legacyScans.get(marker);
    return 0;
  }
  const scan = (async () => {
    const lookupFileStamp = (code, id, digest) =>
      getLegacyDemoStamp(namespace, steamId, hash(steamId + ':' + code), id, digest, context.dbPath);
    const receipts = await loadLegacy(steamId, { dataRoot, lookupFileStamp });
    let restored = 0;
    for (const entry of receipts) {
      const verified = existingOrRecord(context, entry.sharecode, entry);
      if (await restoreReceipt(context, entry.sharecode, verified)) restored++;
    }
    await redis.set(marker, '1');
    return restored;
  })().finally(() => legacyScans.delete(marker));
  legacyScans.set(marker, scan);
  return scan;
}

function accountContext(steamId, dataRoot, redis) {
  return { namespace: config.pipelineNamespace, steamId, redis, dbPath: path.join(dataRoot, 'steam_imports.sqlite3') };
}

async function restoreArchived(context, dataRoot, resolve, loadArchived) {
  const { namespace, steamId, redis, dbPath } = context;
  const prefix = namespace + ':user:' + steamId + ':archived-roster-v1:';
  let restored = 0;
  try {
    if (!await redis.set(prefix + 'scan', '1', { NX: true, EX: 3600 })) return 0;
    const proofKey = candidate => prefix + hash(JSON.stringify([
      candidate.sharecode, candidate.matchId, candidate.checksum, candidate.mapName, candidate.steamIds,
    ]));
    async function due(candidate) {
      const state = JSON.parse(await redis.get(proofKey(candidate)) || 'null');
      if (!state) return { attempts: 0 };
      return state.retryAt && state.retryAt <= Date.now() ? state : null;
    }
    let remaining = 2;
    async function confirmRoster(candidate) {
      const previous = await due(candidate);
      if (!previous || !remaining) return null;
      remaining--;
      let gc;
      try {
        gc = await resolve(candidate.sharecode);
      } catch {
        // A missing session or a timeout leaves this local candidate unconfirmed.
      }
      const confirmed = matchesArchivedRoster(candidate, gc);
      if (confirmed) return confirmed;
      const attempts = previous.attempts + 1;
      const roster = gc?.replayEvidence?.steamIds;
      const complete = gc?.matchID === candidate.matchId && gc.replayEvidence?.mapName &&
        Array.isArray(roster) && new Set(roster).size === 10 && roster.length === 10;
      const delay = complete ? 0 : ARCHIVE_RETRY_MS[attempts - 1];
      await redis.set(proofKey(candidate), JSON.stringify({ attempts, retryAt: delay ? Date.now() + delay : null }));
      return null;
    }
    const entries = await loadArchived(steamId, {
      dataRoot, confirmRoster, maxArchivedLookups: 2, shouldCheck: async candidate => Boolean(await due(candidate)),
      lookupFileStamp: (code, id, digest) => getLegacyDemoStamp(namespace, steamId, hash(steamId + ':' + code), id, digest, dbPath),
      async alreadyImported(sharecode) {
        const receipt = getSteamImport(namespace, steamId, hash(steamId + ':' + sharecode), dbPath);
        if (!receipt) return false;
        if (await restoreReceipt(context, sharecode, receipt)) restored++;
        return true;
      },
    });
    for (const entry of entries) {
      const verified = existingOrRecord(context, entry.sharecode, entry);
      if (await restoreReceipt(context, entry.sharecode, verified)) restored++;
    }
  } catch {
    // Archive discovery is optional; the ordinary history and its imports are already available.
    log('warn', 'steam_archived_history_deferred');
  }
  return restored;
}

async function restoreConfirmedSteamImport(steamId, sharecode, receipt, { dataRoot = DATA_ROOT, redis = redisClient } = {}) {
  if (!isValidSteamId(steamId) || typeof sharecode !== 'string' || !STEAM_SHARECODE.test(sharecode)) return false;
  const context = accountContext(steamId, dataRoot, redis);
  const stored = getSteamImport(context.namespace, steamId, hash(steamId + ':' + sharecode), context.dbPath);
  if (!stored || stored.matchId !== receipt?.matchId || stored.checksum !== receipt.checksum) return false;
  return restoreReceipt(context, sharecode, stored);
}

// Called only after Steam accepts the account, authorization code and supplied match.
async function recoverSteamHistory(steamId, knownCode, {
  dataRoot = DATA_ROOT, redis = redisClient, loadLegacy = findLegacySteamImports, loadArchived = findArchivedSteamImports,
  resolve = code => require('./steamGateway').resolveReplayRoster(code),
} = {}) {
  if (!isValidSteamId(steamId) || typeof knownCode !== 'string' || !STEAM_SHARECODE.test(knownCode)) {
    throw new TypeError('Invalid Steam history recovery account or match');
  }
  const context = accountContext(steamId, dataRoot, redis);
  let restored = await restoreLegacy(context, dataRoot, loadLegacy);
  const identity = hash(steamId + ':' + knownCode);
  let receipt = getSteamImport(context.namespace, steamId, identity, context.dbPath);
  if (!receipt) {
    const candidate = await findPrivateImport(steamId, knownCode, identity, dataRoot, resolve);
    if (candidate) receipt = existingOrRecord(context, knownCode, candidate);
  }
  if (receipt && await restoreReceipt(context, knownCode, receipt)) restored++;
  if (loadArchived) restored += await restoreArchived(context, dataRoot, resolve, loadArchived);
  return restored;
}

module.exports = { recoverSteamHistory, restoreConfirmedSteamImport };
