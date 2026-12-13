const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');
const { decodeSteamSharecode } = require('../services/steamSharecode');
const config = require('../services/config');
const { recoverSteamHistory, restoreConfirmedSteamImport } = require('../services/recoverSteamHistory');
const { getSteamImport, recordSteamImport } = require('../services/steamImportStore');

const steamId = '76561197960265729';
const other = '76561197960265730';
const code = 'CSGO-GADqf-jjyJ8-cSP2r-smZRo-TO2xK';
const alias = code.slice(5).replaceAll('-', '');
const sha = value => crypto.createHash('sha256').update(value).digest('hex');
const identity = sha(steamId + ':' + code);
const namespace = config.pipelineNamespace;

function redisFixture() {
  const strings = new Map(), hashes = new Map(), scores = new Map();
  return {
    strings, hashes, scores, failNextExec: false,
    async get(key) { return strings.get(key); },
    async set(key, value, options = {}) {
      if (options.NX && strings.has(key)) return null;
      strings.set(key, value);
      return 'OK';
    },
    async hGet(key, field) { return hashes.get(key + '|' + field); },
    async zScore(key, member) { return scores.get(key + '|' + member); },
    multi() {
      const operations = [], client = this;
      return {
        hSet(key, field, value) { operations.push(() => hashes.set(key + '|' + field, value)); return this; },
        zAdd(key, { score, value }) { operations.push(() => scores.set(key + '|' + value, score)); return this; },
        del(key) { operations.push(() => strings.delete(key)); return this; },
        async exec() {
          if (client.failNextExec) { client.failNextExec = false; throw new Error('test Redis outage'); }
          operations.forEach(run => run());
        },
      };
    },
  };
}

async function setup(t) {
  const dataRoot = await fs.mkdtemp(path.join(os.tmpdir(), 'stratai-history-recovery-'));
  t.after(() => fs.rm(dataRoot, { recursive: true, force: true }));
  const redis = redisFixture();
  const dbPath = path.join(dataRoot, 'steam_imports.sqlite3');
  const options = { dataRoot, redis, loadLegacy: async () => [], loadArchived: null, resolve: () => assert.fail('Unexpected GC request') };
  return { dataRoot, redis, dbPath, options, run: () => recoverSteamHistory(steamId, code, options) };
}

async function privateFixture(t) {
  const f = await setup(t);
  const raw = path.join(f.dataRoot, 'demos', 'http-' + identity + '.dem');
  await fs.mkdir(path.dirname(raw));
  const bytes = Buffer.concat([Buffer.from('PBDEMS2\0'), Buffer.alloc(110 * 1024)]);
  const checksum = sha(bytes);
  await fs.writeFile(raw, bytes);
  await fs.writeFile(raw + '.sha256', checksum);
  const matchId = 'http-' + sha(identity + ':' + checksum).slice(0, 32);
  const bundle = path.join(f.dataRoot, 'exports', 'match_' + matchId);
  await fs.mkdir(path.join(bundle, 'canonical/core'), { recursive: true });
  const artifacts = [];
  for (const [type, fields] of Object.entries({
    match_metadata: { source: { source: 'steam_gc_http', checksum_sha256: checksum } },
    participants: { players: [{ steam_id: steamId, player_id: 'steam:' + steamId }] }, match: { map_name: 'de_nuke' },
  })) {
    const schema = 'stratai.' + type + '@1';
    const relative = 'canonical/core/' + type + '.json';
    const json = JSON.stringify({ schema_id: schema, match_id: matchId, ...fields });
    await fs.writeFile(path.join(bundle, relative), json);
    artifacts.push({ path: relative, schema_id: schema, bytes: Buffer.byteLength(json), sha256: sha(json) });
  }
  await fs.writeFile(path.join(bundle, 'manifest.json'), JSON.stringify({
    match_id: matchId, checksum, validation_status: 'passed', validator_version: 'test', artifacts,
  }));
  const gc = { matchID: decodeSteamSharecode(code).matchId, replayEvidence: { steamIds: [steamId], mapName: 'de_nuke' } };
  const calls = [];
  f.options.resolve = async (...args) => { calls.push(args); return gc; };
  return { ...f, raw, matchId, checksum, gc, calls };
}

test('recovers a local private replay with fresh GC membership, even with no HTTP permission', async t => {
  const f = await privateFixture(t);
  assert.equal(await f.run(), 1);
  assert.deepEqual(f.calls, [[code]]);
  const receipt = getSteamImport(namespace, steamId, identity, f.dbPath);
  assert.deepEqual(receipt, { matchId: f.matchId, checksum: f.checksum, matchDate: null });
  assert.equal(f.redis.strings.size, 1); // Only the legacy recovery marker, never an HTTP permission.
  assert.equal(JSON.parse(await f.redis.hGet(namespace + ':user:' + steamId + ':pipeline', code)).stage, 'completed');
  assert.equal(await f.run(), 0);
  f.redis.hashes.clear();
  f.redis.scores.clear();
  assert.equal(await restoreConfirmedSteamImport(other, code, receipt, f.options), false);
  assert.equal(await restoreConfirmedSteamImport(steamId, code, { ...receipt, matchId: 'another' }, f.options), false);
  assert.equal(await restoreConfirmedSteamImport(steamId, code, receipt, f.options), true);
  assert.equal(await f.run(), 0);
  assert.equal(f.calls.length, 1);
});

test('an incorrect roster or GC match never grants access and a later attempt can succeed', async t => {
  const f = await privateFixture(t);
  const expected = f.gc.matchID;
  f.gc.matchID = '10';
  await assert.rejects(f.run(), /another match/);
  f.gc.matchID = expected;
  f.gc.replayEvidence.steamIds = [other];
  await assert.rejects(f.run());
  f.gc.replayEvidence.steamIds = [steamId, other];
  await assert.rejects(f.run());
  assert.equal(f.redis.scores.size, 0);
  assert.equal(getSteamImport(namespace, steamId, identity, f.dbPath), null);
  f.gc.replayEvidence.steamIds = [steamId];
  assert.equal(await f.run(), 1);
});

test('rejects altered raw bytes before requesting a roster', async t => {
  const f = await privateFixture(t);
  await fs.appendFile(f.raw, 'tampered');
  assert.equal(await f.run(), 0);
  assert.equal(f.calls.length, 0);
  assert.equal(getSteamImport(namespace, steamId, identity, f.dbPath), null);
});

test('failed restores retry, reuse earlier checksums and only mark the account after Redis commits', async t => {
  const f = await setup(t);
  const entry = { sharecode: code, matchId: alias, checksum: sha('demo'), matchDate: '', fileStamp: '1:2:3:4:5' };
  let scans = 0;
  f.options.loadLegacy = async (account, { dataRoot, lookupFileStamp }) => {
    assert.equal(account, steamId);
    assert.equal(dataRoot, f.dataRoot);
    assert.equal(lookupFileStamp(code, alias, entry.checksum), scans === 0 ? null : entry.fileStamp);
    assert.equal(lookupFileStamp(code, alias, sha('other-demo')), null);
    scans++;
    return [entry];
  };
  f.redis.failNextExec = true;
  await assert.rejects(f.run(), /test Redis outage/);
  assert.equal(f.redis.strings.size, 0);
  assert.equal(f.redis.scores.size, 0);
  assert.equal(await f.run(), 1);
  assert.equal(scans, 2);
  assert.equal(await f.run(), 0);
  assert.equal(scans, 2);
  f.redis.strings.clear();
  f.redis.hashes.clear();
  f.redis.scores.clear();
  assert.equal(await f.run(), 1);
  assert.equal(scans, 3);
});

test('legacy recovery preserves a different previously confirmed receipt', async t => {
  const f = await setup(t);
  const existing = { steamId, identity, matchId: '101', checksum: sha('previous') };
  recordSteamImport(namespace, existing, f.dbPath);
  f.options.loadLegacy = async () => [{ sharecode: code, matchId: alias, checksum: sha('new') }];
  assert.equal(await f.run(), 1);
  assert.equal(getSteamImport(namespace, steamId, identity, f.dbPath).matchId, existing.matchId);
  assert.equal(await f.redis.zScore(namespace + ':user:' + steamId + ':processed', alias), undefined);
});

const archiveCodes = [
  'CSGO-R7U6E-GJ8VQ-Ux2t9-ouEvr-NqLVB', 'CSGO-vBV6E-GJ8VQ-Ux2t9-ouEvr-NqLVB',
  'CSGO-AAAAA-BBBBB-CCCCC-DDDDD-EEEEE',
];
const archivePlayers = Array.from({ length: 10 }, (_, index) => String(BigInt(steamId) + BigInt(index)));
const gcDate = '2026-02-14T20:01:02.000Z';

function simulatedArchive(f, archiveCount = 1) {
  const candidates = archiveCodes.slice(0, archiveCount).map(sharecode => ({
    sharecode, alias: sharecode.slice(5).replaceAll('-', ''), matchId: decodeSteamSharecode(sharecode).matchId,
    mapName: 'de_nuke', steamIds: archivePlayers, checksum: sha(sharecode),
  }));
  f.options.loadArchived = async (account, { alreadyImported, confirmRoster, shouldCheck, maxArchivedLookups }) => {
    assert.equal(account, steamId);
    assert.equal(maxArchivedLookups, 2);
    const confirmed = [];
    for (const candidate of candidates) {
      if (await alreadyImported(candidate.sharecode) || !await shouldCheck(candidate)) continue;
      const verified = await confirmRoster(candidate);
      if (verified) confirmed.push({ ...candidate, matchId: candidate.alias, matchDate: verified.matchDate });
    }
    return confirmed;
  };
  return candidates;
}

test('ordinary history is committed before optional GC, only an exact roster grants an additional import', async t => {
  const f = await privateFixture(t);
  const candidates = simulatedArchive(f, 3);
  const requests = [];
  f.options.resolve = async requested => {
    requests.push(requested);
    if (requested === code) return f.gc;
    assert.ok(getSteamImport(namespace, steamId, identity, f.dbPath));
    const candidate = candidates.find(row => row.sharecode === requested);
    return { matchID: candidate.matchId, matchDate: gcDate,
      replayEvidence: { mapName: candidate.mapName, steamIds: requested === archiveCodes[0] ? archivePlayers :
        [...archivePlayers.slice(0, 9), '76561197960265759'] } };
  };
  assert.equal(await f.run(), 2);
  assert.deepEqual(requests, [code, archiveCodes[0], archiveCodes[1]]);
  const receipt = getSteamImport(namespace, steamId, sha(steamId + ':' + archiveCodes[0]), f.dbPath);
  assert.deepEqual(receipt, { matchId: candidates[0].alias, checksum: candidates[0].checksum, matchDate: gcDate });
  assert.equal(getSteamImport(namespace, steamId, sha(steamId + ':' + archiveCodes[1]), f.dbPath), null);
  assert.equal(await f.run(), 0);
  assert.equal(requests.length, 3);
  f.redis.strings.delete(namespace + ':user:' + steamId + ':archived-roster-v1:scan'); // scan cooldown elapsed
  assert.equal(await f.run(), 0);
  assert.deepEqual(requests, [code, archiveCodes[0], archiveCodes[1], archiveCodes[2]]);
  f.redis.hashes.clear();
  f.redis.scores.clear();
  f.redis.strings.delete(namespace + ':user:' + steamId + ':archived-roster-v1:scan');
  assert.equal(await f.run(), 2);
  assert.equal(requests.length, 4);
});

test('incomplete archive evidence retries at bounded intervals while committed history stays available', async t => {
  const f = await setup(t);
  simulatedArchive(f);
  let seconds = 0;
  const now = Date.now();
  t.mock.method(Date, 'now', () => now + seconds * 1000);
  let calls = 0;
  f.options.resolve = async () => { calls++; throw new Error('test GC unavailable'); };
  const runAt = async (elapsed, expectedCalls) => {
    seconds = elapsed;
    f.redis.strings.delete(namespace + ':user:' + steamId + ':archived-roster-v1:scan');
    assert.equal(await f.run(), 0);
    assert.equal(calls, expectedCalls);
  };
  await runAt(0, 1);
  await runAt(1, 1);
  await runAt(3601, 2);
  await runAt(3602, 2);
  await runAt(25 * 3600 + 2, 3);
  await runAt(60 * 86400, 3);
  assert.equal(f.redis.scores.size, 0);
});

test('an optional archive read error leaves the current private import available', async t => {
  const f = await privateFixture(t);
  f.options.loadArchived = async () => { throw new Error('test archive unavailable'); };
  assert.equal(await f.run(), 1);
  assert.ok(getSteamImport(namespace, steamId, identity, f.dbPath));
});
