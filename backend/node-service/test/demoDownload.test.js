process.env.SESSION_SECRET_KEY = 'test-secret';

const test = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('crypto');
const fs = require('fs/promises');
const os = require('os');
const path = require('path');
const dns = require('node:dns');
const http = require('node:http');
const { EventEmitter } = require('node:events');
const { Readable } = require('node:stream');
const config = require('../services/config');

const {
  cleanupPartialDownloads,
  downloadDemo,
  normalizeGcDemoUrl,
  validateDemoUrl,
  validateLegacyGcDemoUrl,
  validateExistingDemo,
} = require('../services/demoDownload');

const gcHttpUrl = 'http://replay123.valve.net/730/003123456789012345678_1234567890.dem.bz2';
const validBzip = Buffer.from('QlpoOTFBWSZTWev5Cn4AAybOQMAAEAAWAkgAAAEACCAAMQAwEVNBmpEBBqhRRDM765LEEH4u5IpwoSHX8hT8', 'base64');
const invalidDemoBzip = Buffer.from('QlpoOTFBWSZTWVru2CUAAydRwMAAAAImA4QAAAIACCAAMQDTTQIqDQ9JaAg+yKKISqOduXIIIPxdyRThQkFru2CU', 'base64');

test('only accepts the literal Valve GC replay form for legacy transfers', () => {
  assert.equal(validateLegacyGcDemoUrl(gcHttpUrl).href, gcHttpUrl);
  const unpadded = gcHttpUrl.replace('003123456789012345678_1234567890', '3123456789012345678_1234');
  assert.equal(validateLegacyGcDemoUrl(unpadded).href, unpadded);
  assert.throws(() => validateDemoUrl(gcHttpUrl), /not allowed/);
  for (const bad of [
    gcHttpUrl.replace('replay123', 'replaycdn'),
    gcHttpUrl.replace('.valve.net', '.steamcontent.com'),
    gcHttpUrl.replace('replay123', 'user:pass@replay123'),
    gcHttpUrl.replace('.net', '.net:80'),
    gcHttpUrl.replace('/730/', '/570/'),
    gcHttpUrl.replace('/730/', '/any/../730/'),
    gcHttpUrl.replace('/730/', '/730/%2f'),
    gcHttpUrl.replace('/730/', '/730/0'),
    gcHttpUrl.replace('.dem', '0.dem'),
    gcHttpUrl + '?token=private',
    gcHttpUrl + '#',
  ]) assert.throws(() => validateLegacyGcDemoUrl(bad), /not allowed/);
});

function fixtureResponse(t, data, statusCode = 200, headers = {}) {
  const calls = [];
  t.mock.method(http, 'get', (url, options, receive) => {
    calls.push({ url, options });
    const response = data instanceof Readable ? data : Readable.from([data]);
    Object.assign(response, { statusCode, headers });
    queueMicrotask(() => receive(response));
    return new EventEmitter();
  });
  return calls;
}

test('legacy transport pins a public address, sends no credentials, and validates decompressed bytes', async t => {
  const directory = await fs.mkdtemp(path.join(os.tmpdir(), 'stratai-legacy-'));
  const destination = path.join(directory, 'match.dem');
  const calls = fixtureResponse(t, validBzip);
  await assert.rejects(downloadDemo(gcHttpUrl, destination), /not allowed/);
  assert.equal(calls.length, 0);
  const download = await downloadDemo(gcHttpUrl, destination, { legacyGcUrl: true });
  assert.equal(download.bytes, 102408);
  assert.equal((await fs.readFile(destination)).subarray(0, 8).toString(), 'PBDEMS2\0');
  assert.equal(calls.length, 1);
  const { options, url } = calls[0];
  assert.equal(url.href, gcHttpUrl);
  assert.equal(options.agent, false);
  assert.equal(options.auth, undefined);
  assert.deepEqual(options.headers ?? {}, {});
  const answers = [{ address: '8.8.8.8', family: 4 }];
  const resolver = t.mock.method(dns, 'lookup', (host, opts, cb) => {
    assert.equal(host, url.hostname);
    assert.deepEqual(opts, { all: true, family: 4 });
    cb(null, answers);
  });
  const lookup = () => new Promise((resolve, reject) => {
    options.lookup(url.hostname, { family: 4 }, (err, address) => err ? reject(err) : resolve(address));
  });
  assert.equal(await lookup(), answers[0].address);
  assert.equal(resolver.mock.callCount(), 1);
  for (const address of ['127.0.0.1', '169.254.169.254', '100.64.0.1', '192.0.2.1', '::1']) {
    answers.push({ address, family: 4 });
    await assert.rejects(lookup(), /public IPv4/);
    answers.pop();
  }
});

test('legacy transfers reject redirects, invalid content and size overruns before publishing', async t => {
  const directory = await fs.mkdtemp(path.join(os.tmpdir(), 'stratai-legacy-invalid-'));
  const destination = path.join(directory, 'match.dem');
  for (const [label, body, status, headers, error] of [
    ['redirect', validBzip, 302, { location: 'https://cdn.steamcontent.com/redirect' }, /redirect/i],
    ['wrong magic', invalidDemoBzip, 200, {}, /CS2 demo/],
    ['broken compression', Buffer.from('not a bzip2 stream'), 200, {}, /bzip|magic/i],
    ['truncated compression', validBzip.subarray(0, -8), 200, {}, /premature|eof|read|buffer/i],
    ['interrupted response', Readable.from((async function* () {
      yield validBzip.subarray(0, 20);
      throw new Error('test connection interrupted');
    })()), 200, {}, /interrupted/],
    ['wire length', validBzip, 200, { 'content-length': String(config.downloadQueue.maxBytes + 1) }, /size limit/],
  ]) await t.test(label, async sub => {
    const calls = fixtureResponse(sub, body, status, headers);
    await assert.rejects(downloadDemo(gcHttpUrl, destination, { legacyGcUrl: true }), error);
    assert.equal(calls.length, 1);
    assert.deepEqual(await fs.readdir(directory), []);
  });
  await t.test('decompressed and incoming stream bounds', async sub => {
    const savedLimit = config.downloadQueue.maxBytes;
    config.downloadQueue.maxBytes = validBzip.length + 1;
    sub.after(() => { config.downloadQueue.maxBytes = savedLimit; });
    const calls = fixtureResponse(sub, validBzip);
    await assert.rejects(downloadDemo(gcHttpUrl, destination, { legacyGcUrl: true }), /size limit/);
    config.downloadQueue.maxBytes = validBzip.length - 1;
    await assert.rejects(downloadDemo(gcHttpUrl, destination, { legacyGcUrl: true }), /compressed.*size limit/i);
    assert.equal(calls.length, 2);
    assert.deepEqual(await fs.readdir(directory), []);
  });
});

test('accepts allowed HTTPS CDNs and rejects unauthenticated HTTP transfers', () => {
  assert.equal(
    validateDemoUrl('https://cdn.steamcontent.com/demo.dem.bz2').protocol,
    'https:',
  );
  assert.throws(() => validateDemoUrl('http://replay196.valve.net/demo.dem.bz2'), /not allowed/);
  assert.throws(
    () => validateDemoUrl('http://cdn.steamcontent.com/demo.dem.bz2'),
    /not allowed/,
  );
  assert.throws(
    () => validateDemoUrl('https://steamcontent.com.attacker.example/demo.dem'),
    /not allowed/,
  );
});

test('upgrades known legacy URLs and never downgrades HTTPS', () => {
  assert.equal(
    normalizeGcDemoUrl('http://replay123.valve.net/demo.dem.bz2').href,
    'https://replay123.valve.net/demo.dem.bz2',
  );
  assert.equal(
    normalizeGcDemoUrl('https://replay123.valve.net/demo.dem.bz2').href,
    'https://replay123.valve.net/demo.dem.bz2',
  );
  assert.throws(
    () => normalizeGcDemoUrl('http://valve.net.attacker.example/demo.dem.bz2'),
    /not allowed/,
  );
  assert.throws(
    () => normalizeGcDemoUrl('ftp://replay123.valve.net/demo.dem.bz2'),
    /not allowed/,
  );
});

test('reuses a demo only when its checksum sidecar is valid', async () => {
  const directory = await fs.mkdtemp(path.join(os.tmpdir(), 'stratai-demo-'));
  const demoPath = path.join(directory, 'match.dem');
  const content = Buffer.alloc(102400, 7);
  const checksum = crypto.createHash('sha256').update(content).digest('hex');
  await fs.writeFile(demoPath, content);
  await fs.writeFile(`${demoPath}.sha256`, checksum);

  const valid = await validateExistingDemo(demoPath);
  assert.equal(valid.checksum, checksum);
  await fs.writeFile(`${demoPath}.sha256`, 'invalid');
  assert.equal(await validateExistingDemo(demoPath), null);
});

test('cleans abandoned partial downloads without touching completed demos', async () => {
  const directory = await fs.mkdtemp(path.join(os.tmpdir(), 'stratai-parts-'));
  const partial = path.join(directory, 'match.dem.part.deadbeef');
  const checksumPartial = path.join(directory, 'match.dem.sha256.part');
  const complete = path.join(directory, 'match.dem');
  await fs.writeFile(partial, 'partial');
  await fs.writeFile(checksumPartial, 'partial');
  await fs.writeFile(complete, 'complete');

  await cleanupPartialDownloads(directory);
  await assert.rejects(fs.stat(partial));
  await assert.rejects(fs.stat(checksumPartial));
  assert.equal((await fs.stat(complete)).isFile(), true);
});
