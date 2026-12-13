const crypto = require('node:crypto');
const { isValidSteamId } = require('./steamId');

const SHARECODE = /^CSGO-(?:[ABCDEFGHJKLMNOPQRSTUVWXYZabcdefhijkmnopqrstuvwxyz23456789]{5}-){4}[ABCDEFGHJKLMNOPQRSTUVWXYZabcdefhijkmnopqrstuvwxyz23456789]{5}$/;
const HOUR = 3600;

function orderedRecentCodes(recent) {
  const ordered = recent.filter(row => typeof row?.sharecode === 'string' && SHARECODE.test(row.sharecode)
      && Number.isFinite(Date.parse(row.matchDate)))
    .sort((a, b) => Date.parse(a.matchDate) - Date.parse(b.matchDate));
  return [...new Set(ordered.map(row => row.sharecode))].slice(0, 8);
}

async function firstAcceptedCode(codes, nextCode, isCurrent) {
  for (const code of codes) {
    if (!await isCurrent()) return null;
    try {
      const successor = await nextCode(code);
      if (successor === code) throw new Error('Steam returned a repeated sharecode');
      return await isCurrent() ? { code, successor } : null;
    } catch (error) {
      if (error.response?.status !== 412) throw error;
    }
  }
  return null;
}

async function findReplacementSteamSeed({
  namespace, redis, steamId, credentialVersion, rejectedCode, isCurrent, nextCode,
}, local = require('./localSteamRecent')) {
  if (!credentialVersion || !isValidSteamId(steamId) || !local.isLocalSteamHistoryEnabled() || !await isCurrent()) return null;
  const fingerprint = crypto.createHash('sha256').update(credentialVersion + ':' + rejectedCode).digest('hex');
  const rejected = namespace + ':user:' + steamId + ':local-reseed:' + fingerprint;
  if (await redis.get(rejected)) return null;
  // This same local snapshot is the input to ordinary recent-history discovery.
  await redis.set(namespace + ':user:' + steamId + ':local-recent:' + credentialVersion, 'checking', { NX: true, EX: HOUR });
  let recent;
  try {
    recent = await local.getLocalSteamRecentCodes(steamId);
  } catch {
    if (await isCurrent()) await redis.set(rejected, '1', { EX: HOUR });
    return null;
  }
  const candidates = orderedRecentCodes(recent).filter(code => code !== rejectedCode);
  const accepted = await firstAcceptedCode(candidates, nextCode, isCurrent);
  if (!accepted && await isCurrent()) await redis.set(rejected, '1', { EX: HOUR });
  return accepted;
}

async function discoverRecentSteamHistory({
  namespace, redis, steamId, credentialVersion, nextCode, enqueue, isAccountedFor,
}, local = require('./localSteamRecent')) {
  if (!credentialVersion || !isValidSteamId(steamId) || !local.isLocalSteamHistoryEnabled()) return;
  const account = namespace + ':user:' + steamId;
  const isCurrent = async () => await redis.hGet(account + ':credentials', 'version') === credentialVersion;
  if (!await isCurrent()) return;
  const marker = account + ':local-recent:' + credentialVersion;
  if (!await redis.set(marker, 'checking', { NX: true, EX: HOUR })) return;

  // The client adapter verifies the active local account and GC roster for each returned game.
  const recent = await local.getLocalSteamRecentCodes(steamId);
  const codes = orderedRecentCodes(recent);
  if (!codes.length || !await isCurrent()) return;
  let missing = false;
  for (const code of codes) {
    if (!await isAccountedFor(steamId, code)) { missing = true; break; }
  }
  if (!missing) {
    await redis.set(marker, 'covered', { EX: 30 * 24 * HOUR });
    return;
  }
  const accepted = await firstAcceptedCode(codes, nextCode, isCurrent);
  if (!await isCurrent()) return;
  if (!accepted) {
    await redis.set(marker, 'rejected', { EX: 24 * HOUR });
    return;
  }
  const queued = await enqueue(steamId, accepted.code, credentialVersion);
  if (!queued?.discovery_job_id) throw new Error('The recent history job was not queued');
  await redis.set(marker, 'queued', { EX: 24 * HOUR });
}

module.exports = { discoverRecentSteamHistory, findReplacementSteamSeed };
