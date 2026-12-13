const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const test = require('node:test');
const { analysisJob, loadPipeline } = require('./helpers/pipelineHarness');

const steamId = '76561197960265729';
const sharecode = 'CSGO-AAAAA-BBBBB-CCCCC-DDDDD-EEEEE';
const identity = crypto.createHash('sha256').update(steamId + ':' + sharecode).digest('hex');

function fixture(initial, options = {}) {
  let state = initial ? JSON.stringify(initial) : null;
  const pipeline = loadPipeline({ ...options, redis: {
    hGet: async () => state,
    hSet: async (_key, _field, value) => { state = value; },
  } });
  return { pipeline, current: () => JSON.parse(state), update: next => { state = JSON.stringify(next); } };
}

test('discovery and backfill reuse work in every live stage, including old refreshed downloads and delayed retries', async () => {
  for (const [queueName, key, jobState, stage] of [
    ['resolveQueue', identity, 'prioritized', 'queued'],
    ['resolveQueue', identity + '-refresh-2', 'active', 'resolving'],
    ['downloadQueue', identity, 'waiting', 'downloading'],
    ['downloadQueue', identity + '-refresh-1', 'delayed', 'retry_wait'],
    ['downloadQueue', identity + '-1730000000000', 'active', 'downloading'],
    ['analysisQueue', identity, 'active', 'analyzing'],
    ['analysisQueue', 'older-manual-retry', 'waiting', 'failed'],
  ]) {
    const { pipeline, current } = fixture({ stage });
    const job = await pipeline[queueName].add('fixture', { steamId, sharecode }, { deduplication: { id: key } });
    job.state = jobState;
    assert.equal(await pipeline.isSharecodeAccountedFor(steamId, sharecode), true);
    assert.equal(await pipeline.enqueueSharecode(steamId, sharecode), null);
    assert.equal(current().stage, stage);
    assert.equal(pipeline.resolveQueue.jobs.length, Number(queueName === 'resolveQueue'));
  }
});

test('a stale snapshot without work or a terminal failure can be requeued; an unavailable replay is quiet on passive checks', async () => {
  for (const [stage, active] of [['queued', false], ['analyzing', false], ['failed', true]]) {
    const { pipeline, current } = fixture({ stage, error_code: 'cdn_url_unavailable', check_owner: true });
    const previous = await pipeline.resolveQueue.add('resolve', { steamId, sharecode }, { deduplication: { id: identity } });
    previous.state = stage === 'queued' ? 'unknown' : 'failed';
    assert.equal(await pipeline.isSharecodeAccountedFor(steamId, sharecode), active);
    const restarted = await pipeline.enqueueSharecode(steamId, sharecode);
    assert.ok(restarted);
    assert.equal(restarted.data.checkOwner, true);
    assert.equal(current().stage, 'queued');
  }
});

test('concurrent callers sharing the original snapshot add one retained job and cannot regress worker progress', async () => {
  const { pipeline, update, current } = fixture();
  const queue = pipeline.resolveQueue;
  const add = queue.add.bind(queue);
  let release;
  let arrived = 0;
  const both = new Promise(resolve => { release = resolve; });
  queue.add = async (...args) => {
    if (++arrived === 2) release();
    await both;
    const job = await add(...args);
    job.state = 'completed'; // The resolver already released its simple-mode deduplication key.
    update({ stage: 'completed', match_id: 'verified', progress: 100 });
    return job;
  };
  await Promise.all([pipeline.enqueueSharecode(steamId, sharecode), pipeline.enqueueSharecode(steamId, sharecode)]);
  assert.equal(queue.jobs.length, 1);
  assert.deepEqual(current(), { stage: 'completed', match_id: 'verified', progress: 100 });
  assert.deepEqual(await pipeline.runResolve(analysisJob({ steamId, sharecode })), { alreadyCompleted: true });
});

test('a 404 forces exactly one fresh link even after a TLS redirect, then reports a terminal unavailable replay', async () => {
  const failure = Object.assign(new Error('missing replay'), { statusCode: 404 });
  const pipeline = loadPipeline({ download: () => { throw failure; }, resolve: async (_code, _retries, fresh) => {
    assert.equal(fresh, true);
    return { matchID: 'fixture', demoUrl: 'https://replay124.valve.net/demo.dem.bz2' };
  } });
  await pipeline.runDownload(analysisJob({ steamId, sharecode, urlRefreshAttempts: 1,
    failedTlsOrigins: ['https://replay123.valve.net'] }));
  const [refresh] = pipeline.resolveQueue.jobs;
  assert.equal(refresh.data.cdnUrlRefreshed, true);
  await pipeline.runResolve(analysisJob(refresh.data));
  const [download] = pipeline.downloadQueue.jobs;
  assert.equal(download.data.demoUrl, 'https://replay124.valve.net/demo.dem.bz2');
  await assert.rejects(pipeline.runDownload(analysisJob(download.data)), { pipelineCode: 'cdn_url_unavailable' });
  assert.equal(pipeline.resolveQueue.jobs.length, 1);
});
