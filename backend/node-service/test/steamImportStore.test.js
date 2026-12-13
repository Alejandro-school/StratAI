const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');
const { recordSteamImport, getSteamImport } = require('../services/steamImportStore');

test('confirmed imports survive reopening, stay account-scoped and resist conflicting retries', async t => {
  const directory = await fs.mkdtemp(path.join(os.tmpdir(), 'stratai-import-store-'));
  t.after(() => fs.rm(directory, { recursive: true, force: true }));
  const filename = path.join(directory, 'steam_imports.sqlite3');
  const namespace = 'stratai:test';
  const entry = {
    steamId: '76561198000000001', identity: '1'.repeat(64), matchId: 'http-' + '2'.repeat(32),
    checksum: 'a'.repeat(64), matchDate: '',
  };
  const otherSteamId = '76561198000000002';
  const read = () => getSteamImport(namespace, entry.steamId, entry.identity, filename);
  assert.equal(read(), null);
  assert.deepEqual(await fs.readdir(directory), []);
  recordSteamImport(namespace, entry, filename);
  assert.deepEqual(read(), { matchId: entry.matchId, checksum: entry.checksum, matchDate: null });
  assert.equal(getSteamImport(namespace, otherSteamId, entry.identity, filename), null);
  assert.equal(getSteamImport('other', entry.steamId, entry.identity, filename), null);
  assert.equal(getSteamImport(namespace, entry.steamId, '3'.repeat(64), filename), null);
  const otherEntry = { ...entry, steamId: otherSteamId, matchId: '9007199254740995' };
  recordSteamImport(namespace, otherEntry, filename);
  const date = '2026-10-12T10:00:00.000Z';
  recordSteamImport(namespace, { ...entry, matchDate: date }, filename);
  recordSteamImport(namespace, entry, filename);
  for (const change of [{ checksum: 'f'.repeat(64) }, { matchId: otherEntry.matchId }]) {
    assert.throws(() => recordSteamImport(namespace, { ...entry, ...change }, filename));
  }
  assert.deepEqual(read(), { matchId: entry.matchId, checksum: entry.checksum, matchDate: date });
  assert.equal(getSteamImport(namespace, otherSteamId, entry.identity, filename).matchId, otherEntry.matchId);
  const compact = { ...entry, identity: '4'.repeat(64), matchId: 'GADqfjjyJ8cSP2rsmZRoTO2xK' };
  recordSteamImport(namespace, compact, filename);
  assert.equal(getSteamImport(namespace, entry.steamId, compact.identity, filename).matchId, compact.matchId);
  for (const invalid of ['I', 'g', 'l', '1']) {
    assert.throws(() => recordSteamImport(namespace, { ...compact, matchId: invalid + compact.matchId.slice(1) }, filename));
  }
  assert.throws(() => recordSteamImport(namespace, { ...entry, identity: 'CSGO-raw-share-code' }, filename));
});
