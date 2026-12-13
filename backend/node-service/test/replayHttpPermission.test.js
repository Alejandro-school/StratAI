const assert = require('node:assert/strict');
const test = require('node:test');
const { isReplayHttpAllowed, setReplayHttpAllowed } = require('../services/replayHttpPermission');

const owner = '76561198000000000';
const other = '76561198000000001';

function createRedis() {
  const keys = new Map();
  return {
    get: async (key) => keys.get(key) ?? null,
    set: async (key, value) => keys.set(key, value),
    del: async (key) => keys.delete(key),
  };
}

test('HTTP permission is off by default, scoped to the namespace and account, and revocable', async () => {
  const redis = createRedis();
  assert.equal(await isReplayHttpAllowed(redis, 'test', owner), false);
  await setReplayHttpAllowed(redis, 'test', owner, true);
  assert.equal(await isReplayHttpAllowed(redis, 'test', owner), true);
  assert.equal(await isReplayHttpAllowed(redis, 'test', other), false);
  assert.equal(await isReplayHttpAllowed(redis, 'other', owner), false);
  await setReplayHttpAllowed(redis, 'test', owner, false);
  assert.equal(await isReplayHttpAllowed(redis, 'test', owner), false);
});

test('HTTP permission rejects invalid identifiers and only honors an explicit grant', async () => {
  const redis = createRedis();
  await assert.rejects(setReplayHttpAllowed(redis, 'test', '*', true));
  assert.equal(await isReplayHttpAllowed(redis, 'test', '*'), false);
  await assert.rejects(setReplayHttpAllowed(redis, 'test', owner, 'false'));
  await redis.set(`test:user:${owner}:replay-http`, 'true');
  assert.equal(await isReplayHttpAllowed(redis, 'test', owner), false);
});
