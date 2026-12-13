const crypto = require('crypto');
const fs = require('fs');
const fsPromises = require('fs/promises');
const dns = require('node:dns');
const http = require('node:http');
const https = require('https');
const net = require('node:net');
const path = require('path');
const { Transform, pipeline } = require('stream');
const { promisify } = require('util');
const unbzip2Stream = require('unbzip2-stream');
const config = require('./config');

const pipelineAsync = promisify(pipeline);
const MAX_REDIRECTS = 3;
const PROGRESS_INTERVAL_BYTES = 16 * 1024 * 1024;
const LEGACY_VALVE_REPLAY_HOST = /^replay\d+\.valve\.net$/;
// Valve emits zero-padded numeric components. Accept the same identifiers without padding.
const LEGACY_GC_REPLAY = /^http:\/\/replay[0-9]{1,6}\.valve\.net\/730\/[0-9]{1,21}_[0-9]{1,10}\.dem\.bz2$/;
const CS2_DEMO_MAGIC = Buffer.from('PBDEMS2\0');
const nonPublicIpv4 = new net.BlockList();
for (const [network, bits] of [
  ['0.0.0.0', 8], ['10.0.0.0', 8], ['100.64.0.0', 10], ['127.0.0.0', 8],
  ['169.254.0.0', 16], ['172.16.0.0', 12], ['192.0.0.0', 24], ['192.0.2.0', 24],
  ['192.88.99.0', 24], ['192.168.0.0', 16], ['198.18.0.0', 15], ['198.51.100.0', 24],
  ['203.0.113.0', 24], ['224.0.0.0', 4], ['240.0.0.0', 4],
]) nonPublicIpv4.addSubnet(network, bits);

function isAllowedHost(hostname) {
  const normalized = hostname.toLowerCase();
  return config.downloadQueue.allowedHosts.some((allowed) => (
    allowed.startsWith('.')
      ? normalized.endsWith(allowed)
      : normalized === allowed
  ));
}

function validateDemoUrl(value) {
  const url = new URL(value);
  const isSecureCdn = url.protocol === 'https:' && isAllowedHost(url.hostname)
    && !url.username && !url.password && (!url.port || url.port === '443');
  if (!isSecureCdn) {
    throw new Error('Demo URL host or protocol is not allowed');
  }
  return url;
}

function normalizeGcDemoUrl(value) {
  const url = new URL(value);
  if (
    url.protocol === 'http:'
    && LEGACY_VALVE_REPLAY_HOST.test(url.hostname.toLowerCase())
  ) {
    url.protocol = 'https:';
  }
  return validateDemoUrl(url.href);
}

function validateLegacyGcDemoUrl(value) {
  if (typeof value !== 'string' || !LEGACY_GC_REPLAY.test(value)) {
    throw new Error('Legacy GC replay URL is not allowed');
  }
  const url = new URL(value);
  if (url.href !== value || !isAllowedHost(url.hostname)) {
    throw new Error('Legacy GC replay URL is not allowed');
  }
  return url;
}

function lookupLegacyReplay(host, _options, callback) {
  // Node connects directly to this vetted result without a second DNS lookup.
  dns.lookup(host, { all: true, family: 4 }, (error, records) => {
    if (error) return callback(error);
    if (!records.length || records.some(({ address, family }) => (
      family !== 4 || !net.isIPv4(address) || nonPublicIpv4.check(address)
    ))) return callback(new Error('Legacy replay requires public IPv4 addresses'));
    callback(null, records[0].address, 4);
  });
}

function validDemoPrefix(chunk, offset) {
  if (offset >= CS2_DEMO_MAGIC.length) return true;
  const end = Math.min(CS2_DEMO_MAGIC.length - offset, chunk.length);
  return chunk.subarray(0, end).equals(CS2_DEMO_MAGIC.subarray(offset, offset + end));
}

async function hasEnoughDiskSpace(directory) {
  if (typeof fsPromises.statfs !== 'function') return true;
  const stats = await fsPromises.statfs(directory);
  return stats.bavail * stats.bsize >= config.downloadQueue.minFreeBytes;
}

async function validateExistingDemo(filePath, requireCs2Header = false) {
  try {
    const [stats, expectedChecksum] = await Promise.all([
      fsPromises.stat(filePath),
      fsPromises.readFile(`${filePath}.sha256`, 'utf8'),
    ]);
    if (
      stats.size < config.downloadQueue.minBytes
      || stats.size > config.downloadQueue.maxBytes
    ) {
      return null;
    }

    const digest = crypto.createHash('sha256');
    let bytes = 0;
    for await (const chunk of fs.createReadStream(filePath)) {
      if (requireCs2Header && !validDemoPrefix(chunk, bytes)) return null;
      digest.update(chunk);
      bytes += chunk.length;
    }
    if (requireCs2Header && bytes < CS2_DEMO_MAGIC.length) return null;
    const checksum = digest.digest('hex');
    return checksum === expectedChecksum.trim()
      ? { filePath, checksum, bytes: stats.size, reused: true }
      : null;
  } catch {
    return null;
  }
}

function openResponse(url, legacyGcUrl, redirectsLeft = MAX_REDIRECTS) {
  return new Promise((resolve, reject) => {
    const transport = legacyGcUrl ? http : https;
    const options = { timeout: 30000 };
    if (legacyGcUrl) {
      Object.assign(options, {
        agent: false, family: 4, autoSelectFamily: false, lookup: lookupLegacyReplay,
        signal: AbortSignal.timeout(config.downloadQueue.timeout),
      });
    }
    const request = transport.get(url, options, (response) => {
      if (
        response.statusCode >= 300
        && response.statusCode < 400
        && response.headers.location
      ) {
        if (legacyGcUrl) {
          response.destroy();
          reject(new Error('Legacy replay redirects are not allowed'));
          return;
        }
        response.resume();
        if (redirectsLeft === 0) {
          reject(new Error('Too many demo download redirects'));
          return;
        }
        try {
          const redirected = validateDemoUrl(new URL(response.headers.location, url).href);
          resolve(openResponse(redirected, false, redirectsLeft - 1));
        } catch (error) {
          reject(error);
        }
        return;
      }

      if (response.statusCode !== 200) {
        if (legacyGcUrl) response.destroy();
        else response.resume();
        const error = new Error(`Demo download returned HTTP ${response.statusCode}`);
        error.statusCode = response.statusCode;
        reject(error);
        return;
      }
      if (legacyGcUrl && Number(response.headers['content-length']) > config.downloadQueue.maxBytes) {
        response.destroy();
        reject(new Error('Compressed demo exceeds configured size limit'));
        return;
      }
      resolve({ response, finalUrl: url });
    });
    request.once('timeout', () => request.destroy(new Error('Demo download timed out')));
    request.once('error', (error) => {
      // A redirect may have reached a different CDN. Keep the origin, not the private replay path.
      error.cdnOrigin = url.origin;
      reject(error);
    });
  });
}

async function writeChecksum(filePath, checksum) {
  const temporary = `${filePath}.sha256.part`;
  await fsPromises.writeFile(temporary, checksum, { encoding: 'utf8', mode: 0o600 });
  await fsPromises.rename(temporary, `${filePath}.sha256`);
}

async function downloadDemo(urlValue, filePath, { onProgress, legacyGcUrl = false } = {}) {
  // Validate transport before touching existing files; redirects are checked again.
  const url = legacyGcUrl ? validateLegacyGcDemoUrl(urlValue) : validateDemoUrl(urlValue);
  const existing = await validateExistingDemo(filePath, legacyGcUrl);
  if (existing) return existing;

  await fsPromises.mkdir(path.dirname(filePath), { recursive: true });
  await Promise.all([
    fsPromises.unlink(filePath).catch((error) => {
      if (error.code !== 'ENOENT') throw error;
    }),
    fsPromises.unlink(`${filePath}.sha256`).catch((error) => {
      if (error.code !== 'ENOENT') throw error;
    }),
  ]);
  if (!(await hasEnoughDiskSpace(path.dirname(filePath)))) {
    const error = new Error('Insufficient disk space for demo download');
    error.code = 'INSUFFICIENT_DISK';
    throw error;
  }

  const partPath = `${filePath}.part.${crypto.randomUUID()}`;
  const digest = crypto.createHash('sha256');
  let bytes = 0;
  let nextProgressBytes = PROGRESS_INTERVAL_BYTES;
  const meter = new Transform({
    transform(chunk, _encoding, callback) {
      if (legacyGcUrl && !validDemoPrefix(chunk, bytes)) {
        callback(new Error('Missing CS2 demo header'));
        return;
      }
      bytes += chunk.length;
      if (bytes > config.downloadQueue.maxBytes) {
        callback(new Error('Demo exceeds configured size limit'));
        return;
      }
      digest.update(chunk);
      if (onProgress && bytes >= nextProgressBytes) {
        nextProgressBytes = bytes + PROGRESS_INTERVAL_BYTES;
        try {
          onProgress(bytes);
        } catch {
          // Progress reporting must not interrupt a valid download.
        }
      }
      callback(null, chunk);
    },
  });

  try {
    const { response, finalUrl } = await openResponse(url, legacyGcUrl);
    const streams = [response];
    if (legacyGcUrl) {
      let compressedBytes = 0;
      streams.push(new Transform({
        transform(chunk, _encoding, callback) {
          compressedBytes += chunk.length;
          if (compressedBytes > config.downloadQueue.maxBytes) {
            callback(new Error('Compressed demo exceeds configured size limit'));
          } else {
            callback(null, chunk);
          }
        },
      }));
    }
    if (finalUrl.pathname.toLowerCase().endsWith('.bz2')) {
      streams.push(unbzip2Stream());
    }
    streams.push(
      meter,
      fs.createWriteStream(partPath, { flags: 'wx', mode: 0o600 }),
    );
    await pipelineAsync(...streams);
    if (bytes < config.downloadQueue.minBytes || (legacyGcUrl && bytes < CS2_DEMO_MAGIC.length)) {
      throw new Error(`Demo is too small (${bytes} bytes)`);
    }

    const checksum = digest.digest('hex');
    await fsPromises.rename(partPath, filePath);
    await writeChecksum(filePath, checksum);
    return { filePath, checksum, bytes, reused: false };
  } catch (error) {
    await fsPromises.unlink(partPath).catch(() => {});
    throw error;
  }
}

async function cleanupPartialDownloads(directory) {
  const entries = await fsPromises.readdir(directory, { withFileTypes: true }).catch(() => []);
  await Promise.all(entries
    .filter((entry) => (
      entry.isFile()
      && (entry.name.includes('.part.') || entry.name.endsWith('.sha256.part'))
    ))
    .map((entry) => fsPromises.unlink(path.join(directory, entry.name)).catch(() => {})));
}

module.exports = {
  cleanupPartialDownloads,
  downloadDemo,
  normalizeGcDemoUrl,
  validateDemoUrl,
  validateLegacyGcDemoUrl,
  validateExistingDemo,
};
