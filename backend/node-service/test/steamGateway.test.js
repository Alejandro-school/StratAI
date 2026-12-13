const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { EventEmitter } = require('node:events');
const { createRequire } = require('node:module');

const gatewayPath = path.resolve(__dirname, '../services/steamGateway.js');
const requireFromGateway = createRequire(gatewayPath);
const source = fs.readFileSync(gatewayPath, 'utf8');
const sharecode = 'CSGO-AAAAA-BBBBB-CCCCC-DDDDD-EEEEE';
const demoUrl = 'https://replay123.valve.net/730/003123456789012345678_1234567890.dem.bz2';

function gatewayHarness() {
  const cache = new Map();
  const requests = [];
  const csgo = new EventEmitter();
  const bot = { client: {}, csgo, activeRequests: 0, available: true };
  // A social relationship must never be consulted to resolve a sharecode.
  Object.defineProperty(bot.client, 'myFriends', { get() { throw new Error('Unexpected friendship check'); } });
  Object.defineProperty(bot, 'friendsListReady', { get() { throw new Error('Unexpected friends-list dependency'); } });
  csgo._send = (_type, _protobuf, payload) => {
    requests.push(payload);
    setImmediate(() => csgo.emit('matchList', [{
      matchid: payload.matchid,
      matchtime: 1,
      roundstatsall: [{ map: demoUrl, match_duration: 100 }],
    }]));
  };
  const pool = {
    bots: [bot], initialize() {}, getPrimaryBot: () => bot,
    getAvailableBot: () => bot.available ? bot : null,
  };
  const replacements = {
    './botPool': { botPool: pool },
    './config': { pipelineNamespace: 'isolated:test', ttl: { demoUrl: 60 } },
    './redisClient': { redisClient: { get: async key => cache.get(key), set: async (key, value) => cache.set(key, value), del: async key => cache.delete(key) } },
  };
  const context = {
    module: { exports: {} },
    require: name => name in replacements ? replacements[name] : requireFromGateway(name),
    setTimeout, clearTimeout, URL,
  };
  vm.runInNewContext(source, context, { filename: gatewayPath });
  return { gateway: context.module.exports, bot, requests, cache, pool };
}

test('resolves a sharecode with no friendship state and only the match token', async () => {
  const { gateway, requests, bot } = gatewayHarness();
  const result = await gateway.resolveSharecode(sharecode);
  assert.equal(result.demoUrl, demoUrl);
  assert.deepEqual(Object.keys(requests[0]).sort(), ['matchid', 'outcomeid', 'token']);
  assert.equal(bot.activeRequests, 0);
});

test('preserves CSGO inside a group when requesting the exact Steam match and token', async () => {
  const { gateway, requests } = gatewayHarness();
  await gateway.resolveReplayRoster('CSGO-ACSGO-jjyJ8-cSP2r-smZRo-TO2xK');
  assert.deepEqual({ ...requests[0] }, { matchid: '3230642215713767580', outcomeid: '2218745058180464783', token: '63781' });
});

test('requires a GC session for uncached demos and can retry after reconnection', async () => {
  const { gateway, bot, requests } = gatewayHarness();
  bot.available = false;
  await assert.rejects(gateway.resolveSharecode(sharecode), /No Steam GC session/);
  assert.equal(requests.length, 0);
  bot.available = true;
  assert.equal((await gateway.resolveSharecode(sharecode)).demoUrl, demoUrl);
});

test('reuses a resolved URL without another GC request', async () => {
  const { gateway, bot, requests } = gatewayHarness();
  await gateway.resolveSharecode(sharecode);
  bot.available = false;
  assert.equal((await gateway.resolveSharecode(sharecode)).demoUrl, demoUrl);
  assert.equal(requests.length, 1);
});

test('prefers native HTTPS from all GC fields and keeps only distinct approved alternatives', async () => {
  const { gateway, bot, cache, requests } = gatewayHarness();
  const legacyHttps = 'https://cdn.steamcontent.com/730/test.dem.bz2';
  bot.csgo._send = (_type, _protobuf, payload) => {
    requests.push(payload);
    setImmediate(() => bot.csgo.emit('matchList', [{
      matchid: payload.matchid,
      roundstatsall: [
        { map: demoUrl.replace('https:', 'http:') },
        { map: 'https://unrelated.example/test.dem' },
        { map: 'de_nuke', match_duration: 93 },
      ],
      roundstats_legacy: { map: legacyHttps, match_duration: 15 },
    }]));
  };
  const result = await gateway.resolveSharecode(sharecode);
  assert.equal(result.demoUrl, legacyHttps);
  assert.equal(result.nativeHttpsCount, 1);
  assert.equal(result.legacyGcDemoUrls, undefined);
  assert.deepEqual(Array.from(result.alternateDemoUrls), [demoUrl]);
  assert.equal(result.matchDuration, 93);

  const [key, json] = [...cache.entries()][0];
  const saved = JSON.parse(json);
  saved.alternateDemoUrls.push(legacyHttps, demoUrl, 'https://unrelated.example/test.dem');
  cache.set(key, JSON.stringify(saved));
  const reused = await gateway.resolveSharecode(sharecode);
  assert.equal(reused.demoUrl, legacyHttps);
  assert.equal(reused.nativeHttpsCount, 1);
  assert.equal(reused.legacyGcDemoUrls, undefined);
  assert.deepEqual(Array.from(reused.alternateDemoUrls), [demoUrl]);
  assert.equal(requests.length, 1);
});

test('exposes literal HTTP candidates only on fresh HTTP-only GC results and keeps the HTTPS attempt first', async () => {
  const { gateway, bot, cache } = gatewayHarness();
  const legacy = demoUrl.replace('https:', 'http:');
  bot.csgo._send = (_type, _protobuf, payload) => {
    setImmediate(() => bot.csgo.emit('matchList', [{
      matchid: payload.matchid,
      watchablematchinfo: { game_map: 'de_nuke' },
      roundstats_legacy: { map: legacy, match_duration: 70, reservation: { account_ids: [1, 2] } },
    }]));
  };
  const result = await gateway.resolveSharecode(sharecode, 0);
  assert.equal(result.demoUrl, legacy.replace('http:', 'https:'));
  assert.equal(result.matchDuration, 70);
  assert.equal(result.nativeHttpsCount, 0);
  assert.equal(result.alternateDemoUrls, undefined);
  assert.deepEqual(Array.from(result.legacyGcDemoUrls), [legacy]);
  assert.deepEqual(Array.from(result.replayEvidence.steamIds), ['76561197960265729', '76561197960265730']);
  assert.equal(result.replayEvidence.mapName, 'de_nuke');
  const [key, json] = [...cache.entries()][0];
  assert.equal(JSON.parse(json).legacyGcDemoUrls, undefined);
  cache.set(key, JSON.stringify({ ...JSON.parse(json), legacyGcDemoUrls: [legacy] }));
  const reused = await gateway.resolveSharecode(sharecode, 0);
  assert.equal(reused.legacyGcDemoUrls, undefined);
  assert.deepEqual(Array.from(reused.replayEvidence.steamIds), Array.from(result.replayEvidence.steamIds));
});

test('a missing demo URL releases the bot before another request', async () => {
  const { gateway, bot } = gatewayHarness();
  bot.csgo._send = (_type, _protobuf, payload) => {
    setImmediate(() => bot.csgo.emit('matchList', [{ matchid: payload.matchid, roundstatsall: [] }]));
  };
  await assert.rejects(gateway.resolveSharecode(sharecode, 0), /did not return a demo URL/);
  assert.equal(bot.activeRequests, 0);
});

test('refreshing an expired CDN URL bypasses the cached resolver result', async () => {
  const { gateway, requests } = gatewayHarness();
  await gateway.resolveSharecode(sharecode);
  await gateway.resolveSharecode(sharecode, 2, true);
  assert.equal(requests.length, 2);
});

test('local replay recovery gets fresh evidence from the requesting GC bot even after its CDN URL expires', async () => {
  const { gateway, bot, cache, pool } = gatewayHarness();
  const unrelated = { csgo: new EventEmitter() };
  pool.bots.push(unrelated);
  await gateway.resolveSharecode(sharecode);
  const before = [...cache.entries()];
  bot.csgo._send = (_type, _protobuf, payload) => setImmediate(() => {
    unrelated.csgo.emit('matchList', [{ matchid: payload.matchid, roundstatsall: [{ reservation: { account_ids: [4] } }] }]);
    bot.csgo.emit('matchList', [{ matchid: payload.matchid, roundstatsall: [{ reservation: { account_ids: [1, 2] } }] }]);
  });
  const result = await gateway.resolveReplayRoster(sharecode);
  assert.deepEqual(Array.from(result.replayEvidence.steamIds), ['76561197960265729', '76561197960265730']);
  assert.equal(result.demoUrl, undefined);
  assert.deepEqual([...cache.entries()], before);
});

test('simultaneous roster lookups for the same numeric match authenticate their own share-code tokens', async () => {
  const { gateway, bot, requests } = gatewayHarness();
  const first = 'CSGO-R7U6E-GJ8VQ-Ux2t9-ouEvr-NqLVB';
  const second = 'CSGO-vBV6E-GJ8VQ-Ux2t9-ouEvr-NqLVB';
  bot.csgo._send = (_type, _protobuf, payload) => {
    requests.push(payload);
    setImmediate(() => bot.csgo.emit('matchList', [{
      matchid: payload.matchid, roundstatsall: [{ reservation: { account_ids: [Number(payload.token)] } }],
    }]));
  };
  const [a, b] = await Promise.all([gateway.resolveReplayRoster(first), gateway.resolveReplayRoster(second)]);
  assert.equal(requests.length, 2);
  assert.equal(requests[0].matchid, requests[1].matchid);
  assert.notEqual(requests[0].token, requests[1].token);
  assert.notDeepEqual(Array.from(a.replayEvidence.steamIds), Array.from(b.replayEvidence.steamIds));
});

test('a synchronous GC transport failure can be retried without an orphaned request', async () => {
  const { gateway, bot } = gatewayHarness();
  const send = bot.csgo._send;
  bot.csgo._send = () => { throw new Error('GC transport unavailable'); };
  await assert.rejects(gateway.resolveSharecode(sharecode), /GC transport unavailable/);
  assert.equal(bot.activeRequests, 0);
  bot.csgo._send = send;
  assert.equal((await gateway.resolveSharecode(sharecode)).demoUrl, demoUrl);
});
