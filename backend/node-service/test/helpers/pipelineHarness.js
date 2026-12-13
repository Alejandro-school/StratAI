const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

// Execute the real pipeline module with only external side effects replaced.
// No Redis connection, Steam client, HTTP request or download can escape this harness.
function loadPipeline({
  download, post, get, resolve, redis = {}, verifyMembership, sign,
  storedImport, recordImport, recoverHistory, restoreImport, discoverRecent, findReplacementSteamSeed,
} = {}) {
  const queues = new Map();
  const requests = [];
  const states = [];
  const hashes = new Map();
  class Queue {
    constructor(name) {
      this.name = name; this.jobs = []; this.keys = { de: 'stratai:contract-test:' + name + ':de' };
      queues.set(name, this);
    }
    toKey(key) { return 'stratai:contract-test:' + this.name + ':' + key; }
    async add(name, data, options) {
      if (options.jobId) {
        const existing = this.jobs.find(job => job.id === options.jobId);
        if (existing) return existing;
      }
      const job = { id: options.jobId || String(this.jobs.length + 1), name, data, options, state: 'waiting' };
      this.jobs.push(job);
      return job;
    }
    async getJobs(types) { return this.jobs.filter(job => !job.state || !types || types.includes(job.state)); }
  }
  class Metric { inc() {} dec() {} observe() {} }
  const transaction = {
    hSet() { return this; }, zAdd() { return this; }, del() { return this; },
    async exec() { return []; },
  };
  const dependencies = {
    crypto: require('node:crypto'), path,
    axios: { get, post: async (url, body, options) => {
      requests.push({ url, body, options });
      return post ? post(url, body, options) : { data: { status: 'success' } };
    } },
    ioredis: class {},
    bullmq: { Queue, Worker: class {}, UnrecoverableError: Error },
    'prom-client': {
      Counter: Metric, Gauge: Metric, Histogram: Metric, Registry: class {},
      collectDefaultMetrics() {},
    },
    './config': {
      pipelineNamespace: 'stratai:contract-test', redis: { url: 'unused' },
      services: { goService: 'http://unused.invalid' }, http: { goTimeout: 1000 },
      credentialEncryptionKey: 'isolated-history-encryption-key',
      steam: { apiKey: 'isolated-api-key' }, cron: { steamRequestSpacing: 1 },
      downloadQueue: { maxRetries: 4, retryBaseDelay: 1 },
    },
    './redisClient': { redisClient: {
      async get() { return null; },
      async hGet(key, field) { return hashes.get(key + ':' + field); },
      async hSet(key, field, value) { hashes.set(key + ':' + field, value); states.push(JSON.parse(value)); },
      async xAdd() {}, async xTrim() {}, multi: () => transaction,
      ...redis,
      async eval(script, options) {
        if (script.includes('-- pipeline-live-work')) {
          for (const queue of queues.values()) {
            if (queue.jobs.some(j => j.options?.deduplication &&
                ['waiting', 'active', 'prioritized', 'delayed', 'waiting-children', 'paused'].includes(j.state) &&
                options.keys.includes(queue.keys.de + ':' + j.options.deduplication.id))) return 1;
          }
          return 0;
        }
        if (!script.includes('-- pipeline-state-transition')) return redis.eval(script, options);
        const [key, stream] = options.keys;
        const [field, value, stage, compare, expected] = options.arguments;
        const old = await this.hGet(key, field) || '';
        if (compare && old !== expected) return 0;
        try { if (stage !== 'completed' && JSON.parse(old)?.stage === 'completed') return 0; } catch {}
        await this.hSet(key, field, value);
        await this.xAdd(stream, '*', { data: value });
        return 1;
      },
    } },
    './steamGateway': { resolveSharecode: resolve || (() => { throw new Error('Steam is forbidden'); }) },
    './steamImportStore': {
      getSteamImport: storedImport || (() => null),
      recordSteamImport: recordImport || (() => {}),
    },
    './recoverSteamHistory': {
      recoverSteamHistory: recoverHistory || (async () => {}),
      restoreConfirmedSteamImport: restoreImport || (async () => {}),
    },
    './recentSteamHistory': {
      discoverRecentSteamHistory: discoverRecent || (async () => {}),
      findReplacementSteamSeed: findReplacementSteamSeed || (async () => null),
    },
    './replayHttpPermission': require('../../services/replayHttpPermission'),
    './replayMembership': {
      assertReplayOwner(steamId, evidence) {
        if (!evidence?.steamIds.includes(steamId)) throw new Error('owner missing');
      },
      verifyReplayMembership: verifyMembership || (() => { throw new Error('No fixture roster'); }),
    },
    './demoDownload': {
      downloadDemo: async (...args) => {
        if (!download) throw new Error('Downloads are forbidden');
        return typeof download === 'function' ? download(...args) : download;
      },
      normalizeGcDemoUrl(value) {
        const url = new URL(value);
        if (url.protocol === 'http:' && /^replay\d+\.valve\.net$/.test(url.hostname)) url.protocol = 'https:';
        if (url.protocol !== 'https:') throw new Error('Unsupported test URL');
        return url;
      },
      cleanupPartialDownloads() {},
    },
    './serviceAuth': { buildServiceHeaders: sign || (() => ({ 'X-Test-Transport': 'isolated' })) },
    './logger': { log() {} },
  };
  const filename = path.resolve(__dirname, '../../services/pipelineV2.js');
  const module = { exports: {} };
  const execute = vm.runInThisContext(
    `(function(require, module, exports, __filename, __dirname) {\n${fs.readFileSync(filename, 'utf8')}\n})`,
    { filename },
  );
  execute((name) => {
    if (!Object.hasOwn(dependencies, name)) throw new Error(`Unstubbed dependency: ${name}`);
    return dependencies[name];
  }, module, module.exports, filename, path.dirname(filename));
  return { ...module.exports, ...module.exports.testHooks, queues, requests, states };
}

function analysisJob(data = {}) {
  const job = {
    attemptsMade: 0,
    data: {
      steamId: 'contract-actor', sharecode: 'contract-sharecode', matchId: 'contract-match',
      demoUrl: 'https://replay123.valve.net/demo.dem.bz2',
      matchDate: '', matchDuration: 0, mapName: 'de_mirage', filePath: '/unused/demo.dem',
      checksum: 'a'.repeat(64), bytes: 200000, ...data,
    },
    async updateProgress() {},
    async updateData(next) { job.data = next; },
    async retry(state, options) { job.retried = { state, options }; },
  };
  return job;
}

module.exports = { loadPipeline, analysisJob };
