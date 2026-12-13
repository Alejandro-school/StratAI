const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');
const { gcReplayEvidence, assertReplayOwner, verifyReplayMembership } = require('../services/replayMembership');

const steamIds = ['76561197960265729', '76561202255233023'];
const evidence = { steamIds, mapName: 'de_nuke' };
const matchId = 'legacy-http-' + 'e'.repeat(64);
const checksum = 'a'.repeat(64);
const unverified = { pipelineCode: 'replay_membership_unverified' };

test('GC evidence uses reservation accounts, including legacy rounds, and the watchable map', () => {
  const match = {
    watchablematchinfo: { game_map: 'de_nuke' },
    roundstatsall: [{ reservation: { account_ids: [1, 0] } }, { map: 'http://replay.valve.net/demo' }],
    roundstats_legacy: { reservation: { account_ids: [4294967295, 1] } },
  };
  assert.deepEqual(gcReplayEvidence(match), evidence);
  assertReplayOwner(steamIds[0], evidence);
  assert.throws(() => assertReplayOwner('76561197960265731', evidence), unverified);
});

test('a map or spectator account cannot establish match ownership', () => {
  const metadata = gcReplayEvidence({
    roundstatsall: [{ map: 'de_nuke', reservation: { tournament_casters_account_ids: [1] } }],
  });
  assert.deepEqual(metadata, { steamIds: [], mapName: 'de_nuke' });
  assert.throws(() => assertReplayOwner(steamIds[0], metadata), unverified);
  assert.throws(() => assertReplayOwner(steamIds[0], { steamIds: [steamIds[0], 42] }), unverified);
});

async function bundle(t, options = {}) {
  const exportsDir = await fs.mkdtemp(path.join(os.tmpdir(), 'stratai-membership-'));
  t.after(() => fs.rm(exportsDir, { recursive: true, force: true }));
  const dir = path.join(exportsDir, 'match_' + matchId);
  await fs.mkdir(path.join(dir, 'canonical', 'core'), { recursive: true });
  const artifacts = [];
  async function write(type, schema, fields) {
    const relative = 'canonical/core/' + type + '.json';
    const content = Buffer.from(JSON.stringify({ schema_id: schema, match_id: matchId, ...fields }));
    await fs.writeFile(path.join(dir, relative), content);
    artifacts.push({
      path: relative, schema_id: schema, bytes: content.length,
      sha256: crypto.createHash('sha256').update(content).digest('hex'),
    });
  }
  await write('participants', 'stratai.participants@1', {
    players: (options.players || steamIds).map(steam_id => ({ steam_id, player_id: 'steam:' + steam_id })),
  });
  await write('match', 'stratai.match@1', { map_name: options.map || 'de_nuke' });
  await write('match_metadata', 'stratai.match_metadata@1', {
    source: { source: 'steam_gc_http', checksum_sha256: checksum, ...options.source },
  });
  await fs.writeFile(path.join(dir, 'manifest.json'), JSON.stringify({
    match_id: matchId, checksum, validation_status: 'passed', validator_version: 'stratai.canonical_validator@2',
    parser_schema_version: 'v16', artifacts, ...options.manifest,
  }));
  return { exportsDir, dir, verify: () => verifyReplayMembership({ matchId, steamId: steamIds[0], checksum, evidence }, exportsDir) };
}

test('verifies owner, the complete roster and the map from committed Go artifacts', async t => {
  const { verify } = await bundle(t, { players: [...steamIds].reverse() });
  await verify();
});

test('rejects a missing opponent, extra player, different map or uncommitted checksum', async t => {
  for (const options of [
    { players: [steamIds[0]] },
    { players: [...steamIds, '76561197960265730'] },
    { players: [steamIds[0], steamIds[0]] },
    { map: 'de_inferno' },
    { manifest: { checksum: '0'.repeat(64) } },
    { manifest: { validation_status: 'failed' } },
    { manifest: { match_id: 'another-match' } },
    { source: { source: 'demo' } },
    { source: { checksum_sha256: 'b'.repeat(64) } },
  ]) {
    const { verify } = await bundle(t, options);
    await assert.rejects(verify(), unverified);
  }
});

test('verification detects replaced artifact bytes and rejects unsafe match paths', async t => {
  const { verify, dir, exportsDir } = await bundle(t);
  await fs.appendFile(path.join(dir, 'canonical/core/participants.json'), ' ');
  await assert.rejects(verify(), unverified);
  await assert.rejects(verifyReplayMembership({ matchId: '../other', steamId: steamIds[0], checksum, evidence }, exportsDir), unverified);
});
