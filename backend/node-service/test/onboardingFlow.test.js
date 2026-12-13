const test = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const { loadPipeline, analysisJob } = require('./helpers/pipelineHarness');
const { findReplacementSteamSeed } = require('../services/recentSteamHistory');

const seed = 'CSGO-AAAAA-BBBBB-CCCCC-DDDDD-EEEEE';
const next = 'CSGO-FFFFF-GGGGG-HHHHH-IIIII-JJJJJ';

function credentials(overrides = {}) {
  const nonce = crypto.randomBytes(12);
  const key = crypto.createHash('sha256').update('isolated-history-encryption-key').digest();
  const cipher = crypto.createCipheriv('aes-256-gcm', key, nonce);
  cipher.setAAD(Buffer.from('v1'));
  const encrypted = Buffer.concat([cipher.update('test-history-code'), cipher.final()]);
  return {
    auth_code: `v1.${Buffer.concat([nonce, encrypted, cipher.getAuthTag()]).toString('base64url')}`,
    known_code: seed, initial_code: seed, version: 'version-1', status: 'pending_validation',
    ...overrides,
  };
}

function setup(get, overrides = {}, redis = {}, hooks = {}) {
  const stored = credentials(overrides);
  const pipelineState = new Map();
  const calls = [];
  const events = [];
  const pipeline = loadPipeline({ get, ...hooks, redis: {
    async hGetAll(key) { return key.endsWith(':credentials') ? stored : {}; },
    async hGet(key, field) {
      return key.endsWith(':credentials') ? stored[field] : pipelineState.get(key + ':' + field);
    },
    async hExists(key, field) { return pipelineState.has(key + ':' + field); },
    async hSet(key, field, value) { pipelineState.set(key + ':' + field, value); },
    async exists() { return 1; },
    async sMembers() { return ['76561198000000000']; },
    async xAdd(_key, _id, { data }) { events.push(JSON.parse(data)); },
    async set() { return true; },
    async eval(_script, options) { calls.push(options); return 1; },
    ...redis,
  } });
  const job = analysisJob({ steamId: '76561198000000000', credentialVersion: 'version-1' });
  job.name = 'discover-user';
  return { pipeline, job, calls, events, stored };
}

test('local recent history runs only after successful Steam validation and cannot stall the live cursor', async () => {
  let release, cursorCommitted;
  const committed = new Promise(resolve => { cursorCommitted = resolve; });
  const optional = new Promise(resolve => { release = resolve; });
  let optionalCalls = 0;
  const hooks = { discoverRecent: async () => { optionalCalls++; await optional; throw new Error('test helper unavailable'); } };
  const active = setup(async (_url, { params }) => params.knowncode === seed ?
    { status: 200, data: { result: { nextcode: next } } } : { status: 204 }, { initial_code: '' },
    { async eval(_script, args) { if (args.arguments.includes(next)) cursorCommitted(); return 1; } }, hooks);
  const live = active.pipeline.runDiscovery(active.job);
  await committed;
  assert.equal(optionalCalls, 1);
  assert.equal(active.pipeline.resolveQueue.jobs[0].data.sharecode, next);
  release();
  assert.deepEqual(await live, { discovered: 1 });
  const invalid = setup(async () => { throw Object.assign(new Error('Steam test response'), { response: { status: 412 } }); }, {}, {}, hooks);
  await assert.rejects(invalid.pipeline.runDiscovery(invalid.job), { pipelineCode: 'steam_credentials_invalid' });
  assert.equal(optionalCalls, 1);
});

const recentSeeds = ['FFFFF', 'GGGGG', 'HHHHH'].map(part => 'CSGO-' + part + '-BBBBB-CCCCC-DDDDD-EEEEE');
const rejectedResponse = () => Object.assign(new Error('Rejected test code'), { response: { status: 412 } });

function staleCursorSetup({ lookup, enabled = true, validated = true, beforeReplace } = {}) {
  const reads = [], changes = [], flags = new Map(), scans = { local: 0, normal: 0 };
  const local = {
    isLocalSteamHistoryEnabled: () => enabled,
    async getLocalSteamRecentCodes(id) {
      assert.equal(id, '76561198000000000');
      scans.local++;
      return recentSeeds.map((sharecode, index) => ({ sharecode, matchDate: new Date(Date.UTC(2026, 10, index + 1)).toISOString() }));
    },
  };
  const out = setup(async (_url, { params }) => {
    assert.equal(params.steamidkey, 'test-history-code');
    const code = params.knowncode;
    reads.push(code);
    if (lookup) return lookup(code, out.stored);
    if (code === seed || code === recentSeeds[0]) throw rejectedResponse();
    return code === recentSeeds[1] ? { status: 200, data: { result: { nextcode: recentSeeds[2] } } } : { status: 204 };
  }, { validated_at: validated ? '2026-07-14T00:00:00Z' : '', status: 'configured' }, {
    async get(key) { return flags.get(key) || null; },
    async set(key, value, options = {}) {
      if (key.endsWith(':rate-limit:steam')) return 'OK';
      if (options.NX && flags.has(key)) return null;
      flags.set(key, value); return 'OK';
    },
    async eval(script, { arguments: args }) {
      const state = out.stored;
      if (script.includes("'validated_at'")) {
        const [version, code, , expected, action] = args;
        if (action === 'replace') beforeReplace?.(state, out.pipeline.resolveQueue.jobs);
        if (version !== state.version || (expected && expected !== state.known_code)) return 0;
        if (code) { changes.push(code); state.known_code = code; }
        if (action === 'replace' && state.initial_code === expected) delete state.initial_code;
        state.status = 'configured'; return 1;
      }
      if (script.includes("'discovery_error_code'")) {
        const [version, status, , , expected] = args;
        if (version !== state.version || (expected && expected !== state.known_code)) return 0;
        state.status = status;
      }
      return 1;
    },
  }, {
    findReplacementSteamSeed: options => findReplacementSteamSeed(options, local),
    discoverRecent: async () => { scans.normal++; },
  });
  return { ...out, reads, changes, scans };
}

test('a previously validated stale cursor resumes from Steam’s earliest accepted match and reuses its successor', async () => {
  const f = staleCursorSetup({ beforeReplace(_state, jobs) {
    assert.deepEqual(jobs.map(job => job.data.sharecode), [recentSeeds[1]]);
    assert.equal(jobs[0].data.checkOwner, true);
  } });
  const originalAccess = f.stored.auth_code;
  assert.deepEqual(await f.pipeline.runDiscovery(f.job), { discovered: 1 });
  assert.deepEqual(f.reads, [seed, ...recentSeeds]);
  assert.deepEqual(f.changes, recentSeeds.slice(1));
  assert.deepEqual(f.pipeline.resolveQueue.jobs.map(job => job.data.sharecode), recentSeeds.slice(1));
  assert.equal(f.stored.known_code, recentSeeds[2]);
  assert.equal(f.stored.initial_code, undefined);
  assert.equal(f.stored.status, 'configured');
  assert.equal(f.stored.auth_code, originalAccess);
  assert.deepEqual(f.scans, { local: 1, normal: 0 });
});

test('revoked credentials, a disabled local client and never-validated accounts cannot replace a rejected cursor', async () => {
  for (const settings of [{}, { enabled: false }, { validated: false }]) {
    const f = staleCursorSetup({ ...settings, lookup() { throw rejectedResponse(); } });
    await assert.rejects(f.pipeline.runDiscovery(f.job), { pipelineCode: 'steam_credentials_invalid' });
    assert.equal(f.stored.known_code, seed);
    assert.equal(f.stored.status, 'needs_credentials');
    assert.deepEqual(f.changes, []);
    assert.deepEqual(f.pipeline.resolveQueue.jobs, []);
    if (settings.enabled === false || settings.validated === false) assert.deepEqual(f.reads, [seed]);
    else {
      assert.deepEqual(f.reads, [seed, ...recentSeeds]);
      await assert.rejects(f.pipeline.runDiscovery(f.job), { pipelineCode: 'steam_credentials_invalid' });
      assert.equal(f.scans.local, 1);
    }
  }
});

test('a credential or cursor replacement during verification or durable enqueue wins the compare-and-set', async () => {
  for (const field of ['version', 'known_code']) {
    for (const stage of ['lookup', 'enqueue']) {
      const f = staleCursorSetup({
        lookup(code, state) {
          if (code === seed) throw rejectedResponse();
          if (stage === 'lookup') state[field] = 'new-owner-setting';
          return { status: 204 };
        },
        beforeReplace(state) { if (stage === 'enqueue') state[field] = 'new-owner-setting'; },
      });
      await assert.rejects(f.pipeline.runDiscovery(f.job), { pipelineCode: 'stale_credential_job' });
      assert.equal(f.stored[field], 'new-owner-setting');
      assert.notEqual(f.stored.status, 'needs_credentials');
      assert.deepEqual(f.changes, []);
      assert.equal(f.pipeline.resolveQueue.jobs.length, stage === 'lookup' ? 0 : 1);
    }
  }
});

test('a failed seed enqueue or temporary Web API error leaves the cursor and previously validated access intact', async () => {
  for (const failure of ['queue', 'Web API']) {
    const f = staleCursorSetup({ lookup(code) {
      if (code === seed) throw rejectedResponse();
      if (failure === 'Web API') throw Object.assign(new Error('temporary Web API outage'), { response: { status: 503 } });
      return { status: 204 };
    } });
    if (failure === 'queue') f.pipeline.resolveQueue.add = async () => { throw new Error('test queue unavailable'); };
    await assert.rejects(f.pipeline.runDiscovery(f.job), /outage|unavailable/);
    assert.equal(f.stored.known_code, seed);
    assert.notEqual(f.stored.status, 'needs_credentials');
    assert.deepEqual(f.changes, []);
  }
});

test('a later HTTP grant retries only unexamined HTTPS failures for this account', async () => {
  const states = [
    'malformed', 'null',
    JSON.stringify({ stage: 'failed', error_code: 'cdn_tls_unavailable', sharecode: seed }),
    JSON.stringify({ stage: 'failed', error_code: 'cdn_tls_unavailable', http_fallback_checked: true, sharecode: next }),
    JSON.stringify({ stage: 'completed', sharecode: next }),
  ];
  const { pipeline, job } = setup(async () => ({ status: 204 }), { initial_code: '' }, {
    get: async () => '1',
    hVals: async key => { assert.match(key, /:user:76561198000000000:pipeline$/); return states; },
  });
  await pipeline.runDiscovery(job);
  assert.deepEqual(pipeline.resolveQueue.jobs.map(item => item.data.sharecode), [seed]);
});

test('first connection queues the supplied match even when Steam has no newer match', async () => {
  const { pipeline, job } = setup(async () => ({ status: 200, data: { result: { nextcode: 'n/a' } } }));
  await pipeline.runDiscovery(job);
  assert.deepEqual(pipeline.resolveQueue.jobs.map(item => item.data.sharecode), [seed]);
});

test('first connection imports the seed and subsequent matches in order', async () => {
  let calls = 0;
  const { pipeline, job } = setup(async () => ({ data: { result: { nextcode: calls++ === 0 ? next : 'n/a' } } }));
  await pipeline.runDiscovery(job);
  assert.deepEqual(pipeline.resolveQueue.jobs.map(item => item.data.sharecode), [seed, next]);
});

test('scheduled discovery resumes at the last queued code across its fifty-match batch limit', async () => {
  const alphabet = 'ABCDEFGHJKLMNOPQRSTUVWXYZabcdefhijkmnopqrstuvwxyz23456789';
  const codes = Array.from({ length: 57 }, (_, index) =>
    'CSGO-AAAAA-BBBBB-CCCCC-DDDDD-EEEE' + alphabet[index]);
  const { pipeline, job, stored } = setup(async (_url, { params }) => {
    const position = codes.indexOf(params.knowncode);
    assert.ok(position >= 0);
    return { status: 200, data: { result: { nextcode: codes[position + 1] || 'n/a' } } };
  }, { known_code: codes[0], initial_code: codes[0] }, {
    async eval(script, options) {
      if (script.includes("'HDEL'")) delete stored.initial_code;
      if (script.includes("'validated_at'") && options.arguments[1]) stored.known_code = options.arguments[1];
      return 1;
    },
  });
  assert.equal((await pipeline.runDiscovery(job)).discovered, 50);
  assert.equal(stored.known_code, codes[50]);
  assert.equal((await pipeline.runDiscovery(job)).discovered, 6);
  assert.equal((await pipeline.runDiscovery(job)).discovered, 0);
  assert.equal(stored.known_code, codes.at(-1));
  assert.deepEqual(pipeline.resolveQueue.jobs.map(item => item.data.sharecode), codes);
});

test('a saved legacy cursor is retried after a queue failure and queued once across scans', async () => {
  const { pipeline, job } = setup(async () => ({ status: 204 }), { initial_code: undefined });
  const { resolveQueue } = pipeline;
  const add = resolveQueue.add.bind(resolveQueue);
  resolveQueue.add = async () => { throw new Error('queue unavailable'); };
  await assert.rejects(pipeline.runDiscovery(job), /queue unavailable/);
  resolveQueue.add = add;
  await pipeline.runDiscovery(job);
  await pipeline.runDiscovery(job);
  assert.deepEqual(resolveQueue.jobs.map(item => item.data.sharecode), [seed]);
});

test('a legacy cursor requires Steam validation and the same credential version', async () => {
  const legacy = { initial_code: undefined };
  const rejected = setup(async () => {
    const error = new Error('Invalid credentials');
    error.response = { status: 412 };
    throw error;
  }, legacy);
  await assert.rejects(rejected.pipeline.runDiscovery(rejected.job));
  assert.equal(rejected.pipeline.resolveQueue.jobs.length, 0);

  const replaced = setup(async () => {
    replaced.stored.version = 'version-2';
    return { status: 204 };
  }, legacy);
  await assert.rejects(replaced.pipeline.runDiscovery(replaced.job), /version has been replaced/);
  assert.equal(replaced.pipeline.resolveQueue.jobs.length, 0);
});

test('the legacy N/A cursor never becomes a seed', async () => {
  const { pipeline, job } = setup(async () => ({ status: 204 }), {
    initial_code: undefined, known_code: 'N/A',
  });
  await pipeline.runDiscovery(job);
  assert.deepEqual(pipeline.resolveQueue.jobs, []);
});

test('rejected credentials cannot queue the supplied match', async () => {
  const { pipeline, job, events } = setup(async () => { const error = new Error('rejected'); error.response = { status: 412 }; throw error; });
  await assert.rejects(pipeline.runDiscovery(job));
  assert.equal(pipeline.resolveQueue.jobs.length, 0);
  assert.equal(events.at(-1).stage, 'failed');
  assert.equal(events.at(-1).error_code, 'steam_credentials_invalid');
});

test('malformed successful Steam responses do not validate history or queue a match', async () => {
  const { pipeline, job } = setup(async () => ({ status: 200, data: {} }));
  await assert.rejects(pipeline.runDiscovery(job), /invalid history response/i);
  assert.equal(pipeline.resolveQueue.jobs.length, 0);
});

test('an already validated account remains configured during a background sync or outage', async () => {
  for (const status of ['discovering', 'retry_wait', 'discovery_failed']) {
    const { pipeline } = setup(undefined, { status, validated_at: '2026-10-15T00:00:00Z' });
    assert.equal((await pipeline.getPipelineStatus('76561198000000000')).configured, true, status);
  }
});

test('missing validation and revoked history access require credentials', async () => {
  for (const stored of [{ status: 'pending_validation' }, { status: 'needs_credentials', validated_at: '2026-10-15T00:00:00Z' }]) {
    const { pipeline } = setup(undefined, stored);
    assert.equal((await pipeline.getPipelineStatus('76561198000000000')).configured, false);
  }
});

test('an explicit empty history response still imports the supplied match', async () => {
  const { pipeline, job } = setup(async () => ({ status: 204 }));
  await pipeline.runDiscovery(job);
  assert.deepEqual(pipeline.resolveQueue.jobs.map(item => item.data.sharecode), [seed]);
});

test('invalid sharecodes and blank response fields never queue the initial match', async () => {
  for (const nextcode of ['https://untrusted.example/demo', '']) {
    const { pipeline, job } = setup(async () => ({ data: { result: { nextcode } } }));
    await assert.rejects(pipeline.runDiscovery(job));
    assert.equal(pipeline.resolveQueue.jobs.length, 0);
  }
});

test('a repeated cursor stops discovery instead of enqueueing the same match fifty times', async () => {
  const { pipeline, job } = setup(async () => ({ data: { result: { nextcode: seed } } }), { initial_code: '' });
  await assert.rejects(pipeline.runDiscovery(job), /repeated sharecode/);
  assert.equal(pipeline.resolveQueue.jobs.length, 0);
});

test('scheduled and manual discovery share a deduplication identity for the current credentials', async () => {
  const { pipeline } = setup();
  await pipeline.triggerDiscovery('76561198000000000', 1);
  await pipeline.runDiscovery({ name: 'scan-users' });
  const [manual, scheduled] = pipeline.discoveryQueue.jobs;
  assert.equal(manual.options.deduplication.id, scheduled.options.deduplication.id);
  assert.equal(manual.data.credentialVersion, 'version-1');
  assert.equal(scheduled.data.credentialVersion, 'version-1');
});
