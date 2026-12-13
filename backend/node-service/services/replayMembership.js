const crypto = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');
const { UnrecoverableError } = require('bullmq');

const EXPORTS_DIR = path.resolve(__dirname, '../../data/exports');
const INDIVIDUAL_STEAM_ID_BASE = 76561197960265728n;
const MAX_ACCOUNT_ID = 0xffffffff;
const MAX_METADATA_BYTES = 1024 * 1024;
const SHA256 = /^[a-f0-9]{64}$/;

function unverified(message = 'Could not verify the committed replay metadata') {
  const error = new UnrecoverableError(message);
  error.pipelineCode = 'replay_membership_unverified';
  return error;
}

function mapName(value) {
  if (typeof value !== 'string' || !/^[a-z0-9]+_[a-z0-9_]+$/i.test(value)) return '';
  return value.toLowerCase();
}

function gcReplayEvidence(match) {
  const rounds = [...(match.roundstatsall || []), match.roundstats_legacy].filter(Boolean);
  const steamIds = new Set();
  for (const round of rounds) {
    for (const accountId of round.reservation?.account_ids || []) {
      if (Number.isInteger(accountId) && accountId > 0 && accountId <= MAX_ACCOUNT_ID) {
        steamIds.add(String(INDIVIDUAL_STEAM_ID_BASE + BigInt(accountId)));
      }
    }
  }
  const gcMap = mapName(match.watchablematchinfo?.game_map) || rounds.map(round => mapName(round.map)).find(Boolean);
  return { steamIds: [...steamIds].sort(), mapName: gcMap || '' };
}

function isIndividualSteamId(id) {
  if (typeof id !== 'string' || !/^\d{17}$/.test(id)) return false;
  const accountId = BigInt(id) - INDIVIDUAL_STEAM_ID_BASE;
  return accountId > 0n && accountId <= BigInt(MAX_ACCOUNT_ID);
}

function assertReplayOwner(steamId, evidence) {
  const ids = evidence?.steamIds;
  if (!Array.isArray(ids) || !ids.length || !ids.every(isIndividualSteamId) ||
      new Set(ids).size !== ids.length) {
    throw unverified('Steam GC returned no usable player roster');
  }
  if (!ids.includes(steamId)) {
    throw unverified('The Steam account is absent from the GC match roster');
  }
}

async function readMetadata(root, relative, catalogEntry) {
  const filename = path.join(root, relative);
  if (path.relative(filename, await fs.realpath(filename)) !== '') throw unverified();
  const handle = await fs.open(filename, 'r');
  try {
    const info = await handle.stat();
    if (!info.isFile() || !info.size || info.size > MAX_METADATA_BYTES) throw unverified();
    const bytes = await handle.readFile();
    if (catalogEntry && (bytes.length !== catalogEntry.bytes ||
        crypto.createHash('sha256').update(bytes).digest('hex') !== catalogEntry.sha256)) {
      throw unverified();
    }
    return JSON.parse(bytes.toString('utf8'));
  } finally {
    await handle.close();
  }
}

async function verifiedArtifact(root, manifest, type, schema) {
  const relative = 'canonical/core/' + type + '.json';
  const entries = manifest.artifacts.filter(entry => entry.path === relative);
  if (entries.length !== 1 || entries[0].schema_id !== schema) throw unverified();
  const data = await readMetadata(root, relative, entries[0]);
  if (data.schema_id !== schema || data.match_id !== manifest.match_id) throw unverified();
  return data;
}

async function verifyReplayMembership({ matchId, steamId, checksum, evidence }, exportsDir = EXPORTS_DIR) {
  assertReplayOwner(steamId, evidence);
  if (typeof matchId !== 'string' || !/^[A-Za-z0-9_-]+$/.test(matchId) || !SHA256.test(checksum)) {
    throw unverified();
  }
  try {
    const root = path.join(await fs.realpath(exportsDir), 'match_' + matchId);
    const manifest = await readMetadata(root, 'manifest.json');
    if (manifest.match_id !== matchId || manifest.checksum !== checksum ||
        manifest.validation_status !== 'passed' || !manifest.validator_version || !Array.isArray(manifest.artifacts)) {
      throw unverified('The committed export manifest does not match the replay');
    }
    const metadata = await verifiedArtifact(root, manifest, 'match_metadata', 'stratai.match_metadata@1');
    if (metadata.source?.source !== 'steam_gc_http' || metadata.source.checksum_sha256 !== checksum) {
      throw unverified('The recorded source does not match the downloaded replay');
    }
    const participants = await verifiedArtifact(root, manifest, 'participants', 'stratai.participants@1');
    const players = participants.players;
    const expected = new Set(evidence.steamIds);
    if (!Array.isArray(players) || players.length !== expected.size ||
        !players.every(player => expected.delete(player?.steam_id) && player.player_id === 'steam:' + player.steam_id)) {
      throw unverified('The parsed players do not match the GC match roster');
    }
    if (evidence.mapName) {
      const match = await verifiedArtifact(root, manifest, 'match', 'stratai.match@1');
      if (mapName(match.map_name) !== evidence.mapName) throw unverified('The parsed map does not match the GC match map');
    }
  } catch (error) {
    // Keep file paths, IDs and roster details out of job errors and user events.
    if (error.pipelineCode === 'replay_membership_unverified') throw error;
    throw unverified();
  }
}

module.exports = { assertReplayOwner, gcReplayEvidence, readMetadata, verifiedArtifact, verifyReplayMembership };
