process.env.SESSION_SECRET_KEY = 'test-session-secret-32-characters-long';
process.env.INTERNAL_SERVICE_SECRET = 'test-internal-secret-32-characters-long';
process.env.ALLOW_UNSIGNED_LOCAL_INTERNAL = 'false';
process.env.PIPELINE_NAMESPACE = `stratai:test:backfill-route:${process.pid}`;

const assert = require('node:assert/strict');
const fs = require('node:fs');
const { createRequire } = require('node:module');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');
const express = require('express');
const { buildServiceHeaders } = require('../services/serviceAuth');
const { redisClient } = require('../services/redisClient');

test('only signed valid backfill requests reach the history queue', {
  skip: process.env.REDIS_INTEGRATION !== 'true',
  timeout: 15000,
}, async () => {
  const calls = [];
  const filename = path.resolve(__dirname, '../controllers/demoController.js');
  const fromController = createRequire(filename);
  const controller = { exports: {} };
  vm.runInNewContext(fs.readFileSync(filename, 'utf8'), {
    module: controller,
    require: name => name === '../services/pipelineV2' ? {
      triggerHistoryBackfill(...args) {
        calls.push(args);
        return { status: 'queued', discovery_job_id: 'backfill-test' };
      },
    } : fromController(name),
  }, { filename });
  const app = express();
  app.use(express.json({ verify(req, _res, bytes) { req.rawBody = bytes; } }));
  app.use(controller.exports);
  const server = await new Promise(resolve => {
    const listener = app.listen(0, '127.0.0.1', () => resolve(listener));
  });
  const route = '/internal/v2/history-backfill';
  const payload = {
    steam_id: '76561198000000000', known_code: 'CSGO-AAAAA-BBBBB-CCCCC-DDDDD-EEEEE', credential_version: 'version-1',
  };
  async function send(data, signed = true) {
    const body = JSON.stringify(data);
    const signature = signed ? buildServiceHeaders('POST', route, body) : {};
    return fetch(`http://127.0.0.1:${server.address().port}${route}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', ...signature }, body,
    });
  }
  try {
    assert.equal((await send(payload, false)).status, 403);
    for (const change of [{ steam_id: 'bad' }, { known_code: 'N/A' }, { credential_version: '' }]) {
      assert.equal((await send({ ...payload, ...change })).status, 400);
    }
    const response = await send(payload);
    assert.equal(response.status, 202);
    assert.deepEqual(await response.json(), { status: 'queued', discovery_job_id: 'backfill-test' });
    assert.deepEqual(calls, [[payload.steam_id, payload.known_code, payload.credential_version]]);
  } finally {
    await new Promise(resolve => server.close(resolve));
    if (redisClient.isOpen) await redisClient.quit();
  }
});
