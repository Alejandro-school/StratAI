const test = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const { CMsgGCCStrike15_v2_MatchList: MatchList } = require('globaloffensive/protobufs/generated/_load');
const { isLocalSteamHistoryEnabled, testHooks } = require('../services/localSteamRecent');

const owner = '76561197960265729';
const fixture = {
  matchid: '3230642215713767580', matchtime: 1700000000,
  watchablematchinfo: { tv_port: 599906796 },
  roundstatsall: [{ reservationid: '3230647599455273103', reservation: { account_ids: [1, 2] } }],
};
const pack = (matches, header = {}) => MatchList.encode(MatchList.fromObject({ msgrequestid: 9141, accountid: 1, matches, ...header })).finish();

test('only an opted-in Windows development instance outside CI enables local Steam', () => {
  assert.equal(isLocalSteamHistoryEnabled('development', 'win32', 'true', ''), true);
  for (const [env, platform, flag, ci] of [['production', 'win32', 'true', ''], ['test', 'win32', 'true', ''],
    ['development', 'linux', 'true', ''], ['development', 'win32', '', ''], ['development', 'win32', 'true', 'true']]) {
    assert.equal(isLocalSteamHistoryEnabled(env, platform, flag, ci), false);
  }
});

test('refuses to invoke the helper for foreign, missing or playing accounts', async () => {
  const session = { account: 1, playing: false, sid: 'S-1-5-21-99' };
  const readMatches = async (id, sid) => { assert.equal(id, owner); assert.equal(sid, session.sid); return ['ok']; };
  assert.deepEqual(await testHooks.readForActiveAccount(owner, async () => session, readMatches), ['ok']);
  for (const changes of [{ account: 0 }, { account: 2 }, { playing: true }, { sid: null }]) {
    assert.deepEqual(await testHooks.readForActiveAccount(owner, async () => ({ ...session, ...changes }), assert.fail), []);
  }
  assert.deepEqual(await testHooks.readForActiveAccount('invalid', assert.fail, assert.fail), []);
});

test('recovers recent codes in chronological order with lossless ids, duplicate removal and roster checks', () => {
  const earlier = { ...fixture, matchid: '3230642215713767579', matchtime: fixture.matchtime - 60 };
  const otherUser = { ...fixture, roundstatsall: [{ reservationid: fixture.roundstatsall[0].reservationid, reservation: { account_ids: [2] } }] };
  const invalid = { ...fixture, watchablematchinfo: {} };
  const result = testHooks.decodeRecentCodes(pack([fixture, otherUser, earlier, invalid, fixture]), owner);
  assert.equal(result.length, 2);
  assert.deepEqual(result[1], { sharecode: 'CSGO-GADqf-jjyJ8-cSP2r-smZRo-TO2xK', matchDate: '2023-11-14T22:13:20.000Z' });
  assert.equal(result[0].matchDate, '2023-11-14T22:12:20.000Z');
  assert.notEqual(result[0].sharecode, result[1].sharecode);
});

test('validates the reply type, target, capacity and size before exposing results', () => {
  assert.deepEqual(testHooks.decodeRecentCodes(pack([fixture], { accountid: 2 }), owner), []);
  assert.deepEqual(testHooks.decodeRecentCodes(pack([fixture], { msgrequestid: 9147 }), owner), []);
  assert.deepEqual(testHooks.decodeRecentCodes(pack(Array(9).fill(fixture)), owner), []);
  assert.throws(() => testHooks.decodeRecentCodes(Buffer.alloc(2 * 1024 * 1024 + 1), owner), /too large/);
});

test('recovers the exact shared code when a group contains the characters CSGO', () => {
  const match = { ...fixture, watchablematchinfo: { tv_port: 63781 },
    roundstatsall: [{ reservationid: '2218745058180464783', reservation: { account_ids: [1, 2] } }] };
  assert.deepEqual(testHooks.decodeRecentCodes(pack([match]), owner), [{
    sharecode: 'CSGO-ACSGO-jjyJ8-cSP2r-smZRo-TO2xK', matchDate: '2023-11-14T22:13:20.000Z',
  }]);
});

test('rejects a modified binary and unexpected files in the native library directory', async t => {
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), 'stratai-test-recent-integrity-'));
  const binary = path.join(dir, 'helper.exe');
  const extra = path.join(dir, 'other.dll');
  t.after(async () => { await fs.rm(binary, { force: true }); await fs.rm(extra, { force: true }); await fs.rmdir(dir); });
  const manifest = { 'helper.exe': crypto.createHash('sha256').update('fixture').digest('hex') };
  await fs.writeFile(binary, 'fixture');
  await testHooks.verifyToolDirectory(dir, manifest);
  await fs.writeFile(binary, 'modified');
  await assert.rejects(testHooks.verifyToolDirectory(dir, manifest), /integrity/);
  await fs.writeFile(extra, 'unlisted');
  await assert.rejects(testHooks.verifyToolDirectory(dir, manifest), /Unexpected local Steam helper files/);
});
