const crypto = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');
const { assertReplayOwner, readMetadata, verifiedArtifact } = require('./replayMembership');
const { isValidSteamId } = require('./steamId');
const { decodeSteamSharecode, encodeSteamSharecode } = require('./steamSharecode');

const DATA_ROOT = path.resolve(__dirname, '../../data');
const HISTORY_DIRS = ['users', 'users_backup_tactical_20260728'];
const DEMO_FILENAME = /^match_([A-Za-z0-9]{25})\.dem$/;
const MAGIC = Buffer.from('PBDEMS2\0');
const SERVER = /^Valve Counter-Strike 2 [a-z0-9_]+ Server \(srcds[a-z0-9.-]+\)$/i;

function decodeAlias(alias) {
  const decoded = decodeSteamSharecode(alias);
  if (!decoded) return null;
  const sharecode = encodeSteamSharecode(decoded);
  if (sharecode.slice(5).replaceAll('-', '') !== alias) return null;
  return { alias, decimal: decoded.matchId, sharecode };
}

async function privateHistory(root, steamId) {
  const byId = new Map();
  for (const dir of HISTORY_DIRS) {
    let data;
    try {
      data = await readMetadata(root, path.join(dir, steamId, 'match_history.json'));
    } catch (error) {
      if (error.code === 'ENOENT' || error instanceof SyntaxError || error.pipelineCode === 'replay_membership_unverified') continue;
      throw error;
    }
    if (data?.steam_id !== steamId || !Array.isArray(data.matches)) continue;
    for (const row of data.matches) {
      if (typeof row?.match_id !== 'string') continue;
      const id = row.match_id.replace(/^match_/, '');
      if (!byId.has(id)) byId.set(id, []);
      byId.get(id).push(row);
    }
  }
  return byId;
}

// Read the first Source 2 command and the bounded CDemoFileHeader protobuf only.
// Field 3 is server_name. A Valve string elsewhere (player, map or payload) is insufficient.
function officialHeader(bytes, map) {
  let pos = 16;
  let end = bytes.length;
  function uint32() {
    let value = 0;
    for (let shift = 0; shift <= 28 && pos < end; shift += 7) {
      const byte = bytes[pos++];
      if (shift === 28 && byte > 15) break;
      value += (byte & 127) * 2 ** shift;
      if (byte < 128) return value;
    }
    throw new Error('Invalid demo header integer');
  }
  if (!bytes.subarray(0, 8).equals(MAGIC) || uint32() !== 1) return false;
  uint32(); // The file-header tick can be the uint32 sentinel.
  const length = uint32();
  if (!length || pos + length > end) return false;
  end = pos + length;
  const fields = new Map();
  while (pos < end) {
    const tag = uint32();
    const wire = tag % 8;
    if (tag < 8) return false;
    if (wire === 0) {
      uint32();
    } else if (wire === 2) {
      const size = uint32();
      if (pos + size > end) return false;
      const field = Math.floor(tag / 8);
      if ([1, 3, 5].includes(field)) {
        if (fields.has(field)) return false;
        fields.set(field, bytes.toString('utf8', pos, pos + size));
      }
      pos += size;
    } else if (wire === 1 || wire === 5) {
      pos += wire === 1 ? 8 : 4;
    } else {
      return false;
    }
  }
  return pos === end && fields.get(1) === MAGIC.toString() && SERVER.test(fields.get(3)) && fields.get(5) === map;
}

function fileStamp(stat) {
  return [stat.dev, stat.ino, stat.size, stat.mtimeNs, stat.ctimeNs].join(':');
}

async function matchesDemo(root, alias, map, checksum, knownStamp) {
  const file = path.join(root, 'demos', 'match_' + alias + '.dem');
  if (path.relative(file, await fs.realpath(file)) !== '') return false;
  const handle = await fs.open(file, 'r');
  try {
    const before = await handle.stat({ bigint: true });
    if (!before.isFile() || before.size > BigInt(Number.MAX_SAFE_INTEGER)) return false;
    const buffer = Buffer.allocUnsafe(256 * 1024);
    const header = await handle.read(buffer, 0, 16 * 1024, 0);
    if (!officialHeader(buffer.subarray(0, header.bytesRead), map)) return false;
    const stamp = fileStamp(before);
    if (stamp === knownStamp) return fileStamp(await handle.stat({ bigint: true })) === stamp && stamp;
    const size = Number(before.size);
    const digest = crypto.createHash('sha256');
    let offset = 0;
    while (offset < size) {
      const count = Math.min(size - offset, buffer.length);
      const { bytesRead } = await handle.read(buffer, 0, count, offset);
      if (!bytesRead) return false;
      digest.update(buffer.subarray(0, bytesRead));
      offset += bytesRead;
    }
    const after = await handle.stat({ bigint: true });
    return fileStamp(after) === stamp && digest.digest('hex') === checksum && stamp;
  } finally {
    await handle.close();
  }
}

function validMatchDate(date) {
  return typeof date === 'string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(date) &&
    Number.isFinite(Date.parse(date)) && new Date(date).toISOString() === date;
}

async function receipt(root, steamId, candidate, rows, lookupFileStamp, archived) {
  const { alias, sharecode } = candidate;
  const bundle = path.join(root, 'exports', 'match_' + alias);
  const manifest = await readMetadata(bundle, 'manifest.json');
  if (manifest.match_id !== alias || !/^[a-f0-9]{64}$/.test(manifest.checksum) ||
      manifest.validation_status !== 'passed' || !manifest.validator_version || !Array.isArray(manifest.artifacts)) return null;
  const roster = await verifiedArtifact(bundle, manifest, 'participants', 'stratai.participants@1');
  if (!Array.isArray(roster.players) || roster.players.filter(p =>
    p?.steam_id === steamId && p.player_id === 'steam:' + steamId).length !== 1) return null;
  let steamIds;
  if (archived) {
    if (roster.players.length !== 10 || !roster.players.every(p => p?.player_id === 'steam:' + p?.steam_id)) return null;
    steamIds = roster.players.map(p => p.steam_id).sort();
    assertReplayOwner(steamId, { steamIds }); // Distinct individual Steam accounts, including this owner.
  }
  const metadata = await verifiedArtifact(bundle, manifest, 'match_metadata', 'stratai.match_metadata@1');
  if (metadata.source?.source !== 'demo' || metadata.source.checksum_sha256 !== manifest.checksum) return null;
  const { map_name: mapName } = await verifiedArtifact(bundle, manifest, 'match', 'stratai.match@1');
  if (!/^[a-z0-9]+_[a-z0-9_]+$/.test(mapName) || rows.some(r => r.map_name && r.map_name !== mapName)) return null;
  const proof = archived && { sharecode, alias, matchId: candidate.decimal, checksum: manifest.checksum, mapName, steamIds };
  if (archived?.shouldCheck && !await archived.shouldCheck(proof)) return null;
  const knownStamp = lookupFileStamp?.(sharecode, alias, manifest.checksum);
  const stamp = await matchesDemo(root, alias, mapName, manifest.checksum, knownStamp);
  if (!stamp) return null;
  // The legacy index copied the GC-backed metadata date or an empty string. Preserve unknown/conflicting dates.
  const dates = new Set(rows.map(r => r.date).filter(validMatchDate));
  return { matchId: alias, sharecode, matchDate: dates.size === 1 ? [...dates][0] : '', checksum: manifest.checksum, mapName,
    ...(lookupFileStamp && { fileStamp: stamp }), ...(archived && { proof }) };
}

async function demoCandidates(root) {
  const demoDir = path.join(root, 'demos');
  let files;
  try {
    if (path.relative(demoDir, await fs.realpath(demoDir)) !== '') return [];
    files = await fs.readdir(demoDir, { withFileTypes: true });
  } catch (error) {
    if (error.code === 'ENOENT') return [];
    throw error;
  }
  const candidates = new Map();
  for (const file of files) {
    const name = file.isFile() && DEMO_FILENAME.exec(file.name);
    if (!name) continue;
    const candidate = decodeAlias(name[1]);
    if (!candidate) continue;
    // Two different share codes claiming the same numeric match cannot disambiguate a decimal history row.
    candidates.set(candidate.decimal, candidates.has(candidate.decimal) ? null : candidate);
  }
  return [...candidates.values()].filter(Boolean).sort((a, b) => a.alias < b.alias ? -1 : 1);
}

async function fileReceipt(root, steamId, candidate, rows, lookupFileStamp, archived) {
  try {
    return await receipt(root, steamId, candidate, rows, lookupFileStamp, archived);
  } catch (error) {
    // Replaced/incomplete bundles and malformed headers cannot establish a receipt.
    if (error.code && error.code !== 'ENOENT') throw error;
    return null;
  }
}

async function findLegacySteamImports(steamId, { dataRoot = DATA_ROOT, lookupFileStamp } = {}) {
  if (!isValidSteamId(steamId)) throw new TypeError('Invalid Steam account');
  const root = await fs.realpath(dataRoot);
  const history = await privateHistory(root, steamId);
  if (!history.size) return [];
  const receipts = [];
  for (const candidate of await demoCandidates(root)) {
    const rows = [...(history.get(candidate.decimal) || []), ...(history.get(candidate.alias) || [])];
    if (!rows.length) continue;
    const entry = await fileReceipt(root, steamId, candidate, rows, lookupFileStamp);
    if (entry) receipts.push(entry);
  }
  return receipts;
}

function matchesArchivedRoster(candidate, gc) {
  if (gc?.matchID !== candidate.matchId || gc.replayEvidence?.mapName !== candidate.mapName ||
      (gc.matchDate != null && gc.matchDate !== '' && !validMatchDate(gc.matchDate))) return null;
  const reported = gc.replayEvidence.steamIds;
  const expected = new Set(candidate.steamIds);
  if (expected.size !== 10 || !Array.isArray(reported) || reported.length !== expected.size ||
      !reported.every(id => expected.delete(id))) return null;
  return { matchDate: gc.matchDate || null };
}

async function findArchivedSteamImports(steamId, {
  dataRoot = DATA_ROOT, alreadyImported, lookupFileStamp, shouldCheck, confirmRoster, maxArchivedLookups = 2,
} = {}) {
  if (!isValidSteamId(steamId)) throw new TypeError('Invalid Steam account');
  if (!confirmRoster || !Number.isInteger(maxArchivedLookups) || maxArchivedLookups < 1) return [];
  const root = await fs.realpath(dataRoot);
  const history = await privateHistory(root, steamId);
  const receipts = [];
  let remaining = Math.min(maxArchivedLookups, 2);
  for (const candidate of await demoCandidates(root)) {
    if (history.has(candidate.decimal) || history.has(candidate.alias) || await alreadyImported?.(candidate.sharecode)) continue;
    const local = await fileReceipt(root, steamId, candidate, [], lookupFileStamp, { shouldCheck });
    if (!local) continue;
    const { proof, ...entry } = local;
    const confirmed = await confirmRoster(proof);
    if (confirmed && (confirmed.matchDate === null || validMatchDate(confirmed.matchDate))) {
      receipts.push({ ...entry, matchDate: confirmed.matchDate });
    }
    if (--remaining === 0) break;
  }
  return receipts;
}

module.exports = { findArchivedSteamImports, findLegacySteamImports, matchesArchivedRoster };
