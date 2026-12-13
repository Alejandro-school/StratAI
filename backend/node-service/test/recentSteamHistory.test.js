const test = require('node:test');
const assert = require('node:assert/strict');
const { discoverRecentSteamHistory } = require('../services/recentSteamHistory');

const steamId = '76561198000000000';
const codes = Array.from('ABCDEFGHJK', letter => 'CSGO-' + letter.repeat(5) + '-AAAAA-BBBBB-CCCCC-DDDDD');
const version = 'fixture-version';
const marker = 'fixture:user:' + steamId + ':local-recent:' + version;
const httpError = status => Object.assign(new Error('Steam test response'), { response: { status } });

function fixture() {
  const keys = new Map(), probes = [], jobs = [], ms = { reads: 0, version };
  const local = {
    isLocalSteamHistoryEnabled: () => true,
    async getLocalSteamRecentCodes(id) {
      assert.equal(id, steamId);
      ms.reads++;
      return codes.map((sharecode, i) => ({ sharecode, matchDate: new Date(Date.UTC(2025, 10, i + 1)).toISOString() })).reverse();
    },
  };
  const options = {
    namespace: 'fixture', steamId, credentialVersion: version,
    redis: {
      async hGet(key, field) { assert.equal(key, 'fixture:user:' + steamId + ':credentials'); assert.equal(field, 'version'); return ms.version; },
      async set(key, state, flags) {
        assert.equal(key, marker); assert.ok(flags.EX > 300);
        if (flags.NX && keys.has(key)) return null;
        keys.set(key, state); return 'OK';
      },
    },
    isAccountedFor: async () => false,
    nextCode: async code => { probes.push(code); return null; },
    async enqueue(...args) {
      assert.equal(keys.get(marker), 'checking');
      jobs.push(args); return { status: 'queued', discovery_job_id: 'backfill-test' };
    },
  };
  return { options, local, probes, jobs, keys, ms, run: () => discoverRecentSteamHistory(options, local) };
}

test('enqueues the oldest accepted authenticated seed even beyond a month, with a fallback after 412', async () => {
  const f = fixture();
  f.options.nextCode = async code => {
    f.probes.push(code);
    if (code === codes[0]) throw httpError(412);
    return codes[2];
  };
  await Promise.all([f.run(), f.run()]);
  assert.deepEqual(f.probes, codes.slice(0, 2));
  assert.deepEqual(f.jobs, [[steamId, codes[1], version]]);
  assert.equal(f.keys.get(marker), 'queued');
  await f.run();
  assert.equal(f.ms.reads, 1);
});

test('a disabled or stale configuration cannot invoke the client, and rotation during a probe prevents enqueue', async () => {
  const f = fixture();
  f.local.isLocalSteamHistoryEnabled = () => false;
  await f.run();
  f.local.isLocalSteamHistoryEnabled = () => true;
  f.ms.version = 'rotated';
  await f.run();
  assert.equal(f.ms.reads, 0);
  assert.equal(f.keys.size, 0);
  f.ms.version = version;
  f.options.nextCode = async () => { f.ms.version = 'rotated'; };
  await f.run();
  assert.deepEqual(f.jobs, []);
});

test('a covered recent history never triggers a Web API lookup or another local client read', async () => {
  const f = fixture(), checked = [];
  f.options.isAccountedFor = async (id, code) => { assert.equal(id, steamId); checked.push(code); return true; };
  await f.run();
  assert.deepEqual(checked, codes.slice(0, 8));
  assert.deepEqual(f.probes, []);
  assert.equal(f.keys.get(marker), 'covered');
  await f.run();
  assert.equal(f.ms.reads, 1);
});

test('rejected seeds are bounded to eight, transient failures stop probing, and a queue failure cannot mark success', async () => {
  for (const status of [412, 503, 'enqueue']) {
    const f = fixture();
    f.options.nextCode = async code => {
      f.probes.push(code);
      if (status !== 'enqueue') throw httpError(status);
    };
    f.options.enqueue = async () => { throw new Error('test Redis outage'); };
    if (status === 412) await f.run();
    else await assert.rejects(f.run());
    assert.deepEqual(f.probes, codes.slice(0, status === 412 ? 8 : 1));
    assert.equal(f.keys.get(marker), status === 412 ? 'rejected' : 'checking');
    await f.run();
    assert.equal(f.ms.reads, 1);
  }
});
