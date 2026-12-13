const test = require('node:test');
const assert = require('node:assert/strict');
const { loadPipeline, analysisJob } = require('./helpers/pipelineHarness');
const { emitRequests } = require('./helpers/emitAnalysisRequest');

test('normal downloads keep all 25 characters of a sharecode with an embedded CSGO group', async () => {
  let destination;
  const pipeline = loadPipeline({ download: async (_url, filePath) => {
    destination = filePath;
    return { filePath, checksum: 'a'.repeat(64), bytes: 200000 };
  } });
  await pipeline.runDownload(analysisJob({ sharecode: 'CSGO-ACSGO-jjyJ8-cSP2r-smZRo-TO2xK' }));
  assert.equal(require('node:path').basename(destination), 'match_ACSGOjjyJ8cSP2rsmZRoTO2xK.dem');
});

test('completed analyses persist the import for this account before Redis publishes it', async () => {
  const order = [];
  const job = analysisJob();
  const pipeline = loadPipeline({
    recordImport(namespace, receipt) {
      assert.equal(namespace, 'stratai:contract-test');
      assert.equal(receipt.steamId, job.data.steamId);
      assert.equal(receipt.checksum, job.data.checksum);
      assert.equal(receipt.matchId, job.data.matchId);
      assert.match(receipt.identity, /^[a-f0-9]{64}$/);
      order.push('durable');
    },
    redis: { multi() { order.push('redis'); throw new Error('Redis offline'); } },
  });
  await assert.rejects(pipeline.runAnalysis(job), /Redis offline/);
  assert.deepEqual(order, ['durable', 'redis']);
});

test('new, default and recovered analysis jobs emit the supported canonical request', async () => {
  const requests = await emitRequests();
  assert.equal(requests.length, 3);
  for (const request of requests) {
    assert.equal(request.parser_schema_version, 'v16');
    assert.equal(request.match_id, 'contract-match');
    assert.equal(request.checksum, 'a'.repeat(64));
    assert.equal(request.demo_path, '/unused/demo.dem');
    assert.match(request.job_id, /^[a-f0-9]{64}$/);
  }
});

test('parser recovery retries only stale contract failures and preserves job identity', async () => {
  const pipeline = loadPipeline();
  const stale = analysisJob({ parserSchemaVersion: 'v11' });
  stale.failedReason = 'Request failed with status code 422';
  const current = analysisJob({ parserSchemaVersion: 'v16' });
  current.failedReason = stale.failedReason;
  const unrelated = analysisJob({ parserSchemaVersion: 'v11' });
  unrelated.failedReason = 'Request failed with status code 503';
  pipeline.analysisQueue.jobs = [stale, current, unrelated];
  const old = { ...stale.data };
  assert.equal(await pipeline.recoverParserUpgradeFailures(), 1);
  assert.deepEqual(stale.data, { ...old, parserSchemaVersion: 'v16' });
  assert.deepEqual(stale.retried, {
    state: 'failed', options: { resetAttemptsMade: true, resetAttemptsStarted: true },
  });
  assert.equal(current.retried, undefined);
  assert.equal(unrelated.retried, undefined);
  assert.equal(pipeline.states[0].error_code, 'parser_upgrade');
  assert.equal(await pipeline.recoverParserUpgradeFailures(), 0);
});

test('a rejected analyzer response never completes the job', async () => {
  const pipeline = loadPipeline({ post: async () => { throw new Error('contract rejected'); } });
  await assert.rejects(pipeline.runAnalysis(analysisJob()), /contract rejected/);
  assert.equal(pipeline.requests.length, 1);
  assert.equal(pipeline.states.some((state) => state.stage === 'completed'), false);
});

test('analysis retries refused connections on startup with a freshly signed identical POST', async (t) => {
  const delays = [];
  t.mock.method(global, 'setTimeout', (callback, ms) => {
    delays.push(ms);
    queueMicrotask(callback);
  });
  const refused = Object.assign(new Error('connect failed'), { code: 'ECONNREFUSED' });
  const aggregate = new AggregateError([refused, refused]);
  const failures = [refused, Object.assign(new Error('connect failed'), { cause: aggregate })];
  const signedBodies = [];
  const pipeline = loadPipeline({
    sign(method, path, body) {
      signedBodies.push([method, path, body.toString()]);
      return { 'X-Service-Nonce': String(signedBodies.length) };
    },
    post: async () => {
      if (failures.length) throw failures.shift();
      return { data: { status: 'success' } };
    },
  });
  const job = analysisJob();
  job.attemptsMade = 2;
  await pipeline.runAnalysis(job);
  assert.equal(pipeline.states.at(-1).stage, 'completed');
  assert.equal(delays.length, 2);
  assert.ok(delays.every(ms => ms > 0));
  assert.deepEqual(pipeline.requests.map(r => r.options.headers['X-Service-Nonce']), ['1', '2', '3']);
  for (const [index, call] of signedBodies.entries()) {
    assert.deepEqual(call, ['POST', '/process-demo', pipeline.requests[0].body]);
    assert.equal(pipeline.requests[index].body, call[2]);
    assert.equal(pipeline.requests[index].options.maxRedirects, 0);
  }
  delays.length = 0;
  const unavailable = loadPipeline({ post: async () => { throw refused; } });
  await assert.rejects(unavailable.runAnalysis(analysisJob()), refused);
  assert.ok(delays.length > 0 && delays.reduce((a, b) => a + b, 0) <= 20000);
  assert.equal(unavailable.requests.length, delays.length + 1);
});

test('analysis does not resubmit ambiguous network failures or HTTP responses within an attempt', async () => {
  for (const error of [
    { code: 'ECONNRESET' }, { code: 'ETIMEDOUT' }, { code: 'ECONNABORTED' },
    { code: 'ECONNRESET', cause: { errors: [{ code: 'ECONNREFUSED' }] } },
    { code: 'ECONNREFUSED', cause: { errors: [{ code: 'ECONNREFUSED' }, { code: 'ETIMEDOUT' }] } },
    { code: 'ECONNREFUSED', response: { status: 422 } }, { response: { status: 503 } },
  ]) {
    const failure = Object.assign(new Error('analyzer request failed'), error);
    const pipeline = loadPipeline({ post: async () => { throw failure; } });
    await assert.rejects(pipeline.runAnalysis(analysisJob()), failure);
    assert.equal(pipeline.requests.length, 1);
  }
});

test('download upgrade recovers pre-v2 transport and v2 TLS negotiation failures once', async () => {
  const pipeline = loadPipeline({ download: async () => { throw new Error('test transfer interrupted'); } });
  const handshake = 'write EPROTO 00:error:0A000410:SSL routines:ssl3_read_bytes:ssl/tls alert handshake failure:SSL alert number 40';
  const legacy = analysisJob({ demoUrl: 'http://replay123.valve.net/demo.dem.bz2' });
  legacy.failedReason = 'write EPROTO: SSL routines:ssl3_read_bytes: handshake failure';
  const v2 = analysisJob({ downloaderVersion: 2 });
  v2.failedReason = handshake;
  const skipped = [
    [2, 'unable to verify the first certificate'],
    [undefined, 'write EPROTO: SSL routines:ssl3_read_bytes:tlsv1 alert certificate expired'],
    [2, 'Demo download returned HTTP 404'],
    [3, handshake],
  ].map(([downloaderVersion, failedReason]) => Object.assign(analysisJob({ downloaderVersion }), { failedReason }));
  pipeline.downloadQueue.jobs = [legacy, v2, ...skipped];
  assert.equal(await pipeline.recoverTlsUpgradeFailures(), 2);
  for (const job of [legacy, v2]) {
    assert.deepEqual(job.retried, {
      state: 'failed', options: { resetAttemptsMade: true, resetAttemptsStarted: true },
    });
    await assert.rejects(pipeline.runDownload(job), /test transfer interrupted/);
    assert.equal(job.data.downloaderVersion, 3);
    assert.equal(job.data.demoUrl, 'https://replay123.valve.net/demo.dem.bz2');
  }
  assert.equal(await pipeline.recoverTlsUpgradeFailures(), 0);
  for (const job of skipped) assert.equal(job.retried, undefined);
});

test('an interrupted download recovery can requeue the same failed job after restart', async () => {
  const pipeline = loadPipeline();
  const job = analysisJob({ downloaderVersion: 2 });
  job.failedReason = 'write EPROTO: SSL routines:ssl3_read_bytes:ssl/tls alert handshake failure:SSL alert number 40';
  pipeline.downloadQueue.jobs = [job];
  const retry = job.retry;
  job.retry = async () => { throw new Error('queue connection lost'); };
  await assert.rejects(pipeline.recoverTlsUpgradeFailures(), /queue connection lost/);
  assert.equal(job.data.downloaderVersion, 2);
  job.retry = retry;
  assert.equal(await pipeline.recoverTlsUpgradeFailures(), 1);
  assert.equal(job.retried.state, 'failed');
});

test('a queued stale version is recorded as the current attempt before sending HTTP', async () => {
  const job = analysisJob({ parserSchemaVersion: 'v11' });
  const pipeline = loadPipeline({ post: async (url, body) => {
    assert.equal(job.data.parserSchemaVersion, 'v16');
    assert.equal(JSON.parse(body).parser_schema_version, job.data.parserSchemaVersion);
    return { data: { status: 'success' } };
  } });
  await pipeline.runAnalysis(job);
  assert.equal(pipeline.requests.length, 1);
  assert.equal(job.data.parserSchemaVersion, 'v16');
});

test('expired CDN links request a fresh resolver result and retain a bounded refresh count', async () => {
  const pipeline = loadPipeline({ download: async () => {
    const error = new Error('URL expired'); error.statusCode = 410; throw error;
  } });
  await pipeline.runDownload(analysisJob());
  assert.equal(pipeline.resolveQueue.jobs[0].data.urlRefreshAttempts, 1);
  assert.equal(pipeline.states.at(-1).stage, 'retry_wait');
  await assert.rejects(pipeline.runDownload(analysisJob({ urlRefreshAttempts: 2 })), /remains unavailable/);
  assert.equal(pipeline.resolveQueue.jobs.length, 1);
});

test('a CDN refresh explicitly bypasses cached URLs in the Steam gateway', async () => {
  let resolverArguments;
  const pipeline = loadPipeline({ resolve: async (...args) => {
    resolverArguments = args;
    return { matchID: 'contract-match', demoUrl: 'https://replay.valve.net/test.dem.bz2' };
  } });
  await pipeline.runResolve(analysisJob({ refreshToken: 'retry-1', urlRefreshAttempts: 1 }));
  assert.deepEqual(resolverArguments, ['contract-sharecode', 2, true]);
  assert.equal(pipeline.downloadQueue.jobs[0].data.urlRefreshAttempts, 1);
});

test('a TLS handshake failure refreshes the same match and downloads it from another Steam origin', async () => {
  const firstUrl = 'https://replay196.valve.net/fixture.dem.bz2';
  const alternative = 'https://cdn.steamcontent.com/fixture.dem.bz2';
  const downloaded = [];
  const pipeline = loadPipeline({
    resolve: async (sharecode, retries, forceRefresh) => {
      assert.equal(sharecode, 'contract-sharecode');
      assert.equal(forceRefresh, true);
      return {
        matchID: 'contract-match', demoUrl: firstUrl,
        alternateDemoUrls: ['https://redirect.steamcontent.com/other-path', alternative],
      };
    },
    download: async (url) => {
      downloaded.push(url);
      if (url === firstUrl) {
        const error = new Error('write EPROTO: SSL routines:ssl3_read_bytes:ssl/tls alert handshake failure');
        error.cdnOrigin = 'https://redirect.steamcontent.com';
        throw error;
      }
      return { filePath: '/unused/demo.dem', checksum: 'a'.repeat(64), bytes: 200000 };
    },
  });
  await pipeline.runDownload(analysisJob({ demoUrl: firstUrl }));
  const refresh = pipeline.resolveQueue.jobs[0].data;
  assert.deepEqual(refresh.failedTlsOrigins, ['https://replay196.valve.net', 'https://redirect.steamcontent.com']);
  await pipeline.runResolve(analysisJob(refresh));
  await pipeline.runDownload(analysisJob(pipeline.downloadQueue.jobs[0].data));
  assert.deepEqual(downloaded, [firstUrl, alternative]);
  assert.equal(pipeline.analysisQueue.jobs.length, 1);
  assert.equal(pipeline.analysisQueue.jobs[0].data.matchId, 'contract-match');
});

test('a refreshed link on the same failed TLS origin reports the secure replay as unavailable', async () => {
  const pipeline = loadPipeline({ resolve: async () => ({
    matchID: 'contract-match', demoUrl: 'https://replay196.valve.net/new-link.dem.bz2',
  }) });
  await assert.rejects(pipeline.runResolve(analysisJob({
    refreshToken: 'retry-1', failedTlsOrigins: ['https://replay196.valve.net'],
  })), { pipelineCode: 'cdn_tls_unavailable' });
  assert.equal(pipeline.downloadQueue.jobs.length, 0);
});

test('certificate verification failures are never treated as legacy TLS negotiation failures', async () => {
  const error = Object.assign(new Error('certificate has expired'), {
    code: 'CERT_HAS_EXPIRED', cdnOrigin: 'https://replay196.valve.net',
  });
  const pipeline = loadPipeline({ download: async () => { throw error; } });
  await assert.rejects(pipeline.runDownload(analysisJob()), { code: 'CERT_HAS_EXPIRED' });
  assert.equal(pipeline.resolveQueue.jobs.length, 0);
  assert.equal(pipeline.analysisQueue.jobs.length, 0);
});

test('only an opted-in owner can import fresh GC HTTP after HTTPS negotiation fails', async () => {
  const steamId = '76561198000000000';
  const demoUrl = 'https://replay196.valve.net/730/12345_67890.dem.bz2';
  const legacyUrl = demoUrl.replace('https:', 'http:');
  const replayEvidence = { steamIds: [steamId] };
  const gc = { matchID: '123', demoUrl, nativeHttpsCount: 0, legacyGcDemoUrls: [legacyUrl], replayEvidence };
  let allowed = true;
  const redis = { get: async () => allowed ? '1' : null };
  const downloaded = [];
  const verified = [];
  const pipeline = loadPipeline({
    resolve: async () => gc, redis,
    download: async (url, filePath, options) => {
      downloaded.push({ url, filePath, options });
      return { filePath, bytes: 257000, checksum: 'a'.repeat(64) };
    },
    verifyMembership: async (data) => verified.push(data),
  });
  const retry = { steamId, refreshToken: 'retry', failedTlsOrigins: [new URL(demoUrl).origin] };
  allowed = false;
  await assert.rejects(pipeline.runResolve(analysisJob(retry)), { pipelineCode: 'cdn_tls_unavailable' });
  allowed = true;
  gc.nativeHttpsCount = 1;
  await assert.rejects(pipeline.runResolve(analysisJob(retry)), { pipelineCode: 'cdn_tls_unavailable' });
  gc.nativeHttpsCount = 0;
  await pipeline.runResolve(analysisJob(retry));
  const job = analysisJob(pipeline.downloadQueue.jobs[0].data);
  allowed = false;
  await assert.rejects(pipeline.runDownload(job), { pipelineCode: 'cdn_http_permission_required' });
  assert.equal(downloaded.length, 0);
  allowed = true;
  await pipeline.runDownload(job);
  assert.equal(downloaded[0].url, legacyUrl);
  assert.equal(downloaded[0].options.legacyGcUrl, true);
  assert.match(downloaded[0].filePath, /http-[a-f0-9]+\.dem$/);
  const analysis = analysisJob(pipeline.analysisQueue.jobs[0].data);
  const completed = await pipeline.runAnalysis(analysis);
  const sent = JSON.parse(pipeline.requests[0].body);
  assert.notEqual(sent.match_id, gc.matchID);
  assert.equal(sent.source, 'steam_gc_http');
  assert.equal(verified[0].matchId, sent.match_id);
  assert.deepEqual(verified[0].evidence, replayEvidence);
  assert.equal(completed.match_id, sent.match_id);
  assert.equal(pipeline.states.at(-1).match_id, completed.match_id);
  assert.equal(pipeline.states.at(-1).transport, 'http');
  const rejected = loadPipeline({ redis, verifyMembership: async () => { throw Error('wrong roster'); } });
  await assert.rejects(rejected.runAnalysis(analysis), /wrong roster/);
  assert.ok(rejected.states.every(s => s.stage !== 'completed'));
});
