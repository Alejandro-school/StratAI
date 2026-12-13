const test = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const { EventEmitter } = require('node:events');
const { loadPipeline, analysisJob } = require('./helpers/pipelineHarness');

const steamId = '76561198000000000';
const code = i => `CSGO-${String(i).padStart(5, '0')}-AAAAA-BBBBB-CCCCC-DDDDD`;
const success = nextcode => ({ status: 200, data: { result: { nextcode } } });

function fixture(lookup) {
  const key = crypto.createHash('sha256').update('isolated-history-encryption-key').digest();
  const nonce = crypto.randomBytes(12);
  const cipher = crypto.createCipheriv('aes-256-gcm', key, nonce);
  cipher.setAAD(Buffer.from('v1'));
  const encrypted = Buffer.concat([cipher.update('fixture-secret'), cipher.final()]);
  const credentials = {
    auth_code: 'v1.' + Buffer.concat([nonce, encrypted, cipher.getAuthTag()]).toString('base64url'),
    version: 'v-1', known_code: code(999), status: 'configured',
  };
  const snapshot = new Map();
  const events = [];
  const reads = [];
  const pipeline = loadPipeline({
    get: async (url, options) => {
      assert.equal(new URL(url).origin, 'https://api.steampowered.com');
      assert.equal(options.maxRedirects, 0);
      assert.equal(options.params.steamidkey, 'fixture-secret');
      assert.equal(options.params.steamid, steamId);
      reads.push(options.params.knowncode);
      return lookup(options.params.knowncode, credentials);
    },
    redis: {
      async set() { return true; },
      async hGetAll(key) { assert.ok(key.endsWith(':credentials')); return { ...credentials }; },
      async hGet(key, field) { return key.endsWith(':credentials') ? credentials[field] : snapshot.get(field); },
      async hSet(key, field, value) { assert.ok(key.endsWith(':pipeline')); snapshot.set(field, value); },
      async xAdd(key, _id, { data }) { assert.ok(key.endsWith(steamId)); events.push(JSON.parse(data)); },
      async eval() { assert.fail('backfill must never update live credentials'); },
    },
  });
  const job = analysisJob({ steamId, knownCode: code(1), credentialVersion: 'v-1' });
  job.name = 'history-backfill';
  job.id = 'test-historical-job';
  job.opts = { attempts: 4 };
  return { pipeline, job, credentials, events, reads, snapshot };
}

test('historical lookup processes more than fifty matches including its seed and preserves the online cursor', async () => {
  const { pipeline, job, credentials, events, snapshot, reads } = fixture(current => {
    const n = Number(current.split('-')[1]);
    return n === 56 ? { status: 204 } : success(code(n + 1));
  });
  const before = { ...credentials };
  assert.deepEqual(await pipeline.runDiscovery(job), { discovered: 56 });
  assert.deepEqual(reads, Array.from({ length: 56 }, (_, i) => code(i + 1)));
  assert.deepEqual(pipeline.resolveQueue.jobs.map(item => item.data.sharecode), reads);
  assert.equal(pipeline.resolveQueue.jobs[0].data.checkOwner, true);
  assert.ok(pipeline.resolveQueue.jobs.slice(1).every(item => !item.data.checkOwner));
  assert.deepEqual(credentials, before);
  assert.equal(events.at(-1).discovered, 56);
  assert.equal(JSON.parse(snapshot.get('history-backfill')).stage, 'discovery_completed');
});

test('failed work resumes at the last durable cursor and detects cycles across retries', async () => {
  let temporary = true;
  const { pipeline, job, reads } = fixture(current => {
    if (current === code(1)) return success(code(2));
    if (temporary) { temporary = false; throw new Error('network unavailable'); }
    return success(code(1));
  });
  await assert.rejects(pipeline.runDiscovery(job), /network unavailable/);
  assert.equal(job.data.cursor, code(2));
  await assert.rejects(pipeline.runDiscovery(job), { pipelineCode: 'history_backfill_failed' });
  assert.deepEqual(reads, [code(1), code(2), code(2)]);
  assert.deepEqual(pipeline.resolveQueue.jobs.map(item => item.data.sharecode), [code(1), code(2)]);
});

test('a concurrent live scan and retries do not move the inclusive historical limit', async () => {
  let temporary = true;
  const { pipeline, job, credentials, reads } = fixture((current, stored) => {
    if (current === code(1)) {
      stored.known_code = code(7);
      return success(code(2));
    }
    if (current === code(2) && temporary) { temporary = false; throw new Error('brief outage'); }
    assert.equal(current, code(2));
    return success(code(3));
  });
  credentials.known_code = code(3);
  await assert.rejects(pipeline.runDiscovery(job), /brief outage/);
  assert.equal(job.data.stopCode, code(3));
  assert.deepEqual(await pipeline.runDiscovery(job), { discovered: 3 });
  assert.deepEqual(reads, [code(1), code(2), code(2)]);
  assert.deepEqual(pipeline.resolveQueue.jobs.map(item => item.data.sharecode), [code(1), code(2), code(3)]);
  assert.equal(credentials.known_code, code(7));
});

test('a seed equal to the live cursor is imported only after Steam validates it', async () => {
  const { pipeline, job, credentials, reads } = fixture(() => success(code(2)));
  credentials.known_code = code(1);
  assert.deepEqual(await pipeline.runDiscovery(job), { discovered: 1 });
  assert.deepEqual(reads, [code(1)]);
  assert.deepEqual(pipeline.resolveQueue.jobs.map(item => item.data.sharecode), [code(1)]);
  assert.equal(pipeline.resolveQueue.jobs[0].data.checkOwner, true);
});

test('a seed newer than the live cursor proceeds to the end of the account history', async () => {
  const { pipeline, job, credentials, reads } = fixture(current => current === code(4) ? success(code(5)) : { status: 204 });
  credentials.known_code = code(2);
  job.data.knownCode = code(4);
  assert.deepEqual(await pipeline.runDiscovery(job), { discovered: 2 });
  assert.deepEqual(reads, [code(4), code(5)]);
  assert.deepEqual(pipeline.resolveQueue.jobs.map(item => item.data.sharecode), [code(4), code(5)]);
});

test('rejected seeds, changed credentials mid-request, and malformed Steam replies never enqueue or change normal history status', async () => {
  const rejected = () => { const error = new Error('rejected'); error.response = { status: 412 }; throw error; };
  const replaced = (_code, saved) => { saved.version = 'v-2'; return success(code(2)); };
  for (const [lookup, expected] of [[rejected, 'history_backfill_seed_invalid'], [replaced, 'stale_credential_job'],
    [() => success('invalid'), undefined]]) {
    const { pipeline, job, credentials, events } = fixture(lookup);
    let failure;
    await assert.rejects(pipeline.runDiscovery(job), err => { failure = err; return err.pipelineCode === expected; });
    const worker = new EventEmitter();
    pipeline.attachWorkerEvents(worker, 'discovery');
    worker.emit('failed', job, failure);
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(pipeline.resolveQueue.jobs.length, 0);
    assert.equal(credentials.status, 'configured');
    assert.equal(credentials.known_code, code(999));
    assert.equal(events.at(-1).stage, 'failed');
    assert.equal(events.at(-1).error_code, expected === 'history_backfill_seed_invalid' ? expected : 'history_backfill_failed');
  }
});

test('identical submitted seeds deduplicate only for the same account and credential version', async () => {
  const { pipeline } = fixture();
  for (const [user, seed, version] of [[steamId, code(1), 'v1'], [steamId, code(1), 'v1'], [steamId, code(2), 'v1'],
    [steamId, code(1), 'v2'], ['other-user', code(1), 'v1']]) {
    assert.equal((await pipeline.triggerHistoryBackfill(user, seed, version)).status, 'queued');
  }
  const ids = pipeline.discoveryQueue.jobs.map(job => job.options.deduplication.id);
  assert.equal(ids[0], ids[1]);
  assert.equal(new Set(ids).size, 4);
});

test('manual seed ownership is checked for HTTPS, downloads and refreshed GC URLs', async () => {
  let member = false;
  let downloads = 0;
  const pipeline = loadPipeline({
    resolve: () => ({ matchID: 1, demoUrl: 'https://replay123.valve.net/demo.dem.bz2', replayEvidence: { steamIds: member ? [steamId] : [] } }),
    download() { downloads++; const error = new Error('expired'); error.statusCode = 410; throw error; },
  });
  const ownerJob = analysisJob({ steamId, sharecode: code(1), checkOwner: true });
  await assert.rejects(pipeline.runResolve(ownerJob), /owner missing/);
  assert.equal(pipeline.downloadQueue.jobs.length, 0);
  member = true;
  await pipeline.runResolve(ownerJob);
  const data = pipeline.downloadQueue.jobs[0].data;
  assert.equal(data.checkOwner, true);
  await assert.rejects(pipeline.runDownload(analysisJob({ ...data, replayEvidence: { steamIds: [] } })), /owner missing/);
  assert.equal(downloads, 0);
  await pipeline.runDownload(analysisJob(data));
  assert.equal(downloads, 1);
  const refresh = pipeline.resolveQueue.jobs[0].data;
  assert.equal(refresh.checkOwner, true);
  member = false;
  await assert.rejects(pipeline.runResolve(analysisJob(refresh)), /owner missing/);
  assert.equal(pipeline.downloadQueue.jobs.length, 1);
});
