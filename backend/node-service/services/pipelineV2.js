const crypto = require('crypto');
const path = require('path');
const axios = require('axios');
const IORedis = require('ioredis');
const {
  Queue,
  Worker,
  UnrecoverableError,
} = require('bullmq');
const {
  Counter,
  Gauge,
  Histogram,
  Registry,
  collectDefaultMetrics,
} = require('prom-client');
const config = require('./config');
const { redisClient } = require('./redisClient');
const { resolveSharecode } = require('./steamGateway');
const { isReplayHttpAllowed } = require('./replayHttpPermission');
const { assertReplayOwner, verifyReplayMembership } = require('./replayMembership');
const { getSteamImport, recordSteamImport } = require('./steamImportStore');
const { recoverSteamHistory, restoreConfirmedSteamImport } = require('./recoverSteamHistory');
const { discoverRecentSteamHistory, findReplacementSteamSeed } = require('./recentSteamHistory');
const {
  cleanupPartialDownloads,
  downloadDemo,
  normalizeGcDemoUrl,
} = require('./demoDownload');
const { buildServiceHeaders } = require('./serviceAuth');
const { log } = require('./logger');

const STEAM_API_URL = 'https://api.steampowered.com/ICSGOPlayers_730/GetNextMatchSharingCode/v1/';
const SHARECODE_PATTERN = /^CSGO-[A-Za-z0-9]{5}(?:-[A-Za-z0-9]{5}){4}$/;
const EMPTY_SHARECODES = new Set(['n/a', 'null', 'none']);
const DEMOS_DIR = path.resolve(__dirname, '../../data/demos');
const GC_RESOLVER_VERSION = 2;
const DEMO_DOWNLOADER_VERSION = 3;
const ANALYZER_AUTH_VERSION = 2;
const ANALYZER_CONNECT_RETRY_MS = [500, 1000, 2000, 4000, 8000];
const PARSER_SCHEMA_VERSION = 'v16';
const prefix = config.pipelineNamespace;
const connection = new IORedis(config.redis.url, {
  maxRetriesPerRequest: null,
  enableReadyCheck: true,
});
const queueOptions = { connection, prefix };
const defaultJobOptions = {
  removeOnComplete: { age: 7 * 24 * 3600, count: 10000 },
  removeOnFail: { age: 30 * 24 * 3600, count: 10000 },
};

const discoveryQueue = new Queue('discovery', { ...queueOptions, defaultJobOptions });
const resolveQueue = new Queue('gc-resolution', { ...queueOptions, defaultJobOptions });
const downloadQueue = new Queue('download', { ...queueOptions, defaultJobOptions });
const analysisQueue = new Queue('analysis', { ...queueOptions, defaultJobOptions });

const metricsRegistry = new Registry();
collectDefaultMetrics({ register: metricsRegistry, prefix: 'stratai_node_' });
const stageDuration = new Histogram({
  name: 'stratai_pipeline_stage_duration_seconds',
  help: 'Pipeline stage duration in seconds',
  labelNames: ['stage', 'result'],
  registers: [metricsRegistry],
  buckets: [0.1, 0.5, 1, 5, 15, 30, 60, 180, 600],
});
const jobsTotal = new Counter({
  name: 'stratai_pipeline_jobs_total',
  help: 'Pipeline job transitions',
  labelNames: ['stage', 'result'],
  registers: [metricsRegistry],
});
const activeJobs = new Gauge({
  name: 'stratai_pipeline_active_jobs',
  help: 'Currently active jobs',
  labelNames: ['stage'],
  registers: [metricsRegistry],
});
const queueWaitDuration = new Histogram({
  name: 'stratai_pipeline_queue_wait_seconds',
  help: 'Time from durable enqueue to processing start',
  labelNames: ['stage'],
  registers: [metricsRegistry],
  buckets: [0.1, 0.5, 1, 5, 15, 30, 60, 300, 900, 3600],
});
const demoSizeBytes = new Histogram({
  name: 'stratai_pipeline_demo_size_bytes',
  help: 'Validated decompressed demo size',
  registers: [metricsRegistry],
  buckets: [
    10 * 1024 * 1024,
    50 * 1024 * 1024,
    100 * 1024 * 1024,
    250 * 1024 * 1024,
    500 * 1024 * 1024,
    1024 * 1024 * 1024,
  ],
});
const retriesTotal = new Counter({
  name: 'stratai_pipeline_retries_total',
  help: 'Pipeline attempts after the initial attempt',
  labelNames: ['stage'],
  registers: [metricsRegistry],
});

let workers = [];
let isStarted = false;

function credentialKey(steamId) {
  return `${prefix}:user:${steamId}:credentials`;
}

function stateKey(steamId) {
  return `${prefix}:user:${steamId}:pipeline`;
}

function eventKey(steamId) {
  return `${prefix}:events:${steamId}`;
}

function jobIdentity(steamId, sharecode) {
  return crypto.createHash('sha256').update(`${steamId}:${sharecode}`).digest('hex');
}

function demoFilePath(sharecode) {
  const cleaned = sharecode.replace(/^CSGO-/, '').replaceAll('-', '');
  return path.join(DEMOS_DIR, `match_${cleaned}.dem`);
}

async function updateCredentialCursor(steamId, version, knownCode, expectedCode = '', replace = false) {
  const key = credentialKey(steamId);
  const result = await redisClient.eval(
    `
      if ARGV[1] ~= '' and redis.call('HGET', KEYS[1], 'version') ~= ARGV[1] then
        return 0
      end
      if ARGV[4] ~= '' and redis.call('HGET', KEYS[1], 'known_code') ~= ARGV[4] then return 0 end
      if ARGV[5] == 'replace' then
        local initial = redis.call('HGET', KEYS[1], 'initial_code')
        if initial and initial ~= '' and initial ~= ARGV[4] then return 0 end
        if initial == ARGV[4] then redis.call('HDEL', KEYS[1], 'initial_code') end
      end
      if ARGV[2] ~= '' then
        redis.call('HSET', KEYS[1], 'known_code', ARGV[2])
      end
      redis.call(
        'HSET',
        KEYS[1],
        'status',
        'configured',
        'validated_at',
        ARGV[3],
        'discovery_error_code',
        ''
      )
      return 1
    `,
    {
      keys: [key],
      arguments: [version || '', knownCode || '', new Date().toISOString(), expectedCode, replace ? 'replace' : 'advance'],
    },
  );
  return result === 1;
}

async function updateCredentialStatus(steamId, version, status, errorCode = '', expectedCode = '') {
  const result = await redisClient.eval(
    `
      if ARGV[1] ~= '' and redis.call('HGET', KEYS[1], 'version') ~= ARGV[1] then
        return 0
      end
      if ARGV[5] ~= '' and redis.call('HGET', KEYS[1], 'known_code') ~= ARGV[5] then return 0 end
      redis.call(
        'HSET',
        KEYS[1],
        'status',
        ARGV[2],
        'discovery_error_code',
        ARGV[3],
        'updated_at',
        ARGV[4]
      )
      return 1
    `,
    {
      keys: [credentialKey(steamId)],
      arguments: [version || '', status, errorCode, new Date().toISOString(), expectedCode],
    },
  );
  return result === 1;
}

async function acknowledgeInitialMatch(steamId, version, sharecode) {
  return redisClient.eval(
    `
      if redis.call('HGET', KEYS[1], 'version') ~= ARGV[1]
        or redis.call('HGET', KEYS[1], 'initial_code') ~= ARGV[2] then
        return 0
      end
      return redis.call('HDEL', KEYS[1], 'initial_code')
    `,
    { keys: [credentialKey(steamId)], arguments: [version || '', sharecode] },
  );
}

function decryptCredential(envelope) {
  const [version, payload] = String(envelope || '').split('.', 2);
  if (version !== 'v1' || !payload) throw new Error('Invalid credential envelope');
  const padded = payload + '='.repeat((4 - (payload.length % 4)) % 4);
  const raw = Buffer.from(padded, 'base64url');
  const nonce = raw.subarray(0, 12);
  const ciphertext = raw.subarray(12, -16);
  const tag = raw.subarray(-16);
  const key = crypto.createHash('sha256').update(config.credentialEncryptionKey).digest();
  const decipher = crypto.createDecipheriv('aes-256-gcm', key, nonce);
  decipher.setAAD(Buffer.from('v1'));
  decipher.setAuthTag(tag);
  return Buffer.concat([decipher.update(ciphertext), decipher.final()]).toString('utf8');
}

async function publishEvent(steamId, event) {
  const payload = JSON.stringify({
    ...event,
    timestamp: new Date().toISOString(),
  });
  const stream = eventKey(steamId);
  await redisClient.xAdd(stream, '*', { data: payload });
  await redisClient.xTrim(stream, 'MAXLEN', 1000, { strategyModifier: '~' }).catch(() => {});
}

async function setPipelineState(steamId, sharecode, state, expectedState) {
  const progressByStage = {
    queued: 0,
    resolving: 10,
    downloading: 30,
    analyzing: 70,
    retry_wait: 0,
    completed: 100,
    failed: 100,
  };
  const payload = {
    sharecode,
    ...state,
    progress: state.progress ?? progressByStage[state.stage] ?? 0,
    timestamp: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  };
  const serialized = JSON.stringify(payload);
  // A downstream worker may finish before Queue.add returns to its producer.
  // Commit the snapshot and its event together, preserving any later completion.
  const updated = await redisClient.eval(`
    -- pipeline-state-transition
    local old = redis.call('HGET', KEYS[1], ARGV[1])
    if ARGV[4] == 'compare' and (old or '') ~= ARGV[5] then return 0 end
    if old and ARGV[3] ~= 'completed' then
      local valid, value = pcall(cjson.decode, old)
      if valid and type(value) == 'table' and value.stage == 'completed' then return 0 end
    end
    redis.call('HSET', KEYS[1], ARGV[1], ARGV[2])
    redis.call('XADD', KEYS[2], 'MAXLEN', '~', 1000, '*', 'data', ARGV[2])
    return 1
  `, { keys: [stateKey(steamId), eventKey(steamId)],
    arguments: [sharecode, serialized, state.stage, expectedState === undefined ? '' : 'compare', expectedState || ''] });
  return updated === 1 ? serialized : null;
}

async function waitForSteamRateSlot() {
  const key = `${prefix}:rate-limit:steam`;
  while (true) {
    const acquired = await redisClient.set(key, '1', {
      NX: true,
      PX: config.cron.steamRequestSpacing,
    });
    if (acquired) return;
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
}

function parsePipelineState(raw) {
  try { return JSON.parse(raw); } catch { return null; }
}

const LIVE_STATES = ['waiting', 'active', 'prioritized', 'delayed', 'waiting-children', 'paused'];

async function hasLiveMatchJob(steamId, sharecode, identity, state, repair = false) {
  // Every successor is added before its parent finishes. Check all the simple-mode dedup keys
  // in one Redis snapshot, including the bounded GC/transport refresh attempts.
  const ids = [identity, identity + '-refresh-1', identity + '-refresh-2', identity + '-refresh-3'];
  const refs = [...ids.map(id => [resolveQueue, id]), ...ids.map(id => [downloadQueue, id]), [analysisQueue, identity]];
  const live = await redisClient.eval(`
    -- pipeline-live-work
    local function inList(key, id)
      local position = redis.pcall('LPOS', key, id)
      if type(position) ~= 'table' then return position end
      -- LPOS is absent on older Redis versions supported by BullMQ.
      for _, item in ipairs(redis.call('LRANGE', key, 0, -1)) do
        if item == id then return true end
      end
      return false
    end
    for i, key in ipairs(KEYS) do
      local job = redis.call('GET', key)
      if job then
        local queue = ARGV[i]
        if redis.call('EXISTS', queue .. job) == 1 and (
          redis.call('ZSCORE', queue .. 'prioritized', job) or redis.call('ZSCORE', queue .. 'delayed', job)
          or redis.call('ZSCORE', queue .. 'waiting-children', job) or inList(queue .. 'active', job)
          or inList(queue .. 'wait', job) or inList(queue .. 'paused', job)
        ) then return 1 end
        if ARGV[#KEYS + 1] == 'repair' then redis.call('DEL', key) end
      end
    end
    return 0
  `, { keys: refs.map(([queue, id]) => queue.keys.de + ':' + id),
    arguments: [...refs.map(([queue]) => queue.toKey('')), repair ? 'repair' : 'read'] });
  if (live) return true;
  if (!state?.stage || state.stage === 'completed') return false;
  // Older refreshed downloads used a timestamp in their key. BullMQ also permits an
  // operator to retry a terminal job without recreating its original deduplication key.
  for (const queue of [resolveQueue, downloadQueue, analysisQueue]) {
    const jobs = await queue.getJobs(LIVE_STATES);
    if (jobs.some(job => job.data.steamId === steamId && job.data.sharecode === sharecode)) return true;
  }
  return false;
}

async function isSharecodeAccountedFor(steamId, sharecode) {
  const identity = jobIdentity(steamId, sharecode);
  const state = parsePipelineState(await redisClient.hGet(stateKey(steamId), sharecode));
  if (state?.stage === 'completed' || getSteamImport(prefix, steamId, identity)) return true;
  if (state?.stage === 'failed' && state.error_code === 'cdn_url_unavailable') return true;
  return hasLiveMatchJob(steamId, sharecode, identity, state);
}

async function enqueueSharecode(steamId, sharecode, priority = 100, { checkOwner = false } = {}) {
  const raw = await redisClient.hGet(stateKey(steamId), sharecode) ?? null;
  const state = parsePipelineState(raw);
  if (state?.stage === 'completed') return null;
  const identity = jobIdentity(steamId, sharecode);
  const receipt = getSteamImport(prefix, steamId, identity);
  if (receipt) {
    await restoreConfirmedSteamImport(steamId, sharecode, receipt);
    return null;
  }
  if (await hasLiveMatchJob(steamId, sharecode, identity, state, true)) return null;
  // Callers racing from one snapshot get the same retained BullMQ job even if the
  // first resolver has already handed off and released its own deduplication key.
  const generation = crypto.createHash('sha256').update(raw ?? '').digest('hex');
  checkOwner ||= state?.check_owner === true;
  const job = await resolveQueue.add(
    'resolve',
    { steamId, sharecode, resolverVersion: GC_RESOLVER_VERSION, ...(checkOwner && { checkOwner }) },
    {
      jobId: identity + '-' + generation,
      priority,
      attempts: 4,
      backoff: { type: 'exponential', delay: 2000, jitter: 0.5 },
      deduplication: { id: identity },
    },
  );
  await setPipelineState(steamId, sharecode, {
    job_id: identity,
    stage: 'queued',
    attempt: 0,
    ...(checkOwner && { check_owner: true }),
  }, raw);
  return job;
}

async function nextHistoryCode(steamId, authCode, currentCode) {
  await waitForSteamRateSlot();
  const response = await axios.get(STEAM_API_URL, {
    params: { key: config.steam.apiKey, steamid: steamId, steamidkey: authCode, knowncode: currentCode },
    timeout: 10000,
    maxRedirects: 0,
  });
  if (response.status === 204) return null;
  const raw = response.data?.result?.nextcode;
  if (typeof raw !== 'string' || !raw.trim()) throw new Error('Steam returned an invalid history response');
  const code = raw.trim();
  if (EMPTY_SHARECODES.has(code.toLowerCase())) return null;
  if (!SHARECODE_PATTERN.test(code)) throw new UnrecoverableError('Steam returned an invalid sharecode');
  return code;
}

function backfillError(code, message) {
  const error = new UnrecoverableError(message);
  error.pipelineCode = code;
  return error;
}

async function publishBackfillState(job, fields) {
  const state = {
    job_id: String(job.id), source: 'history_backfill', updated_at: new Date().toISOString(), ...fields,
  };
  await redisClient.hSet(stateKey(job.data.steamId), 'history-backfill', JSON.stringify(state));
  await publishEvent(job.data.steamId, state);
}

async function runHistoryBackfill(job) {
  const { steamId, knownCode, credentialVersion, visitedCodes = [] } = job.data;
  const credentials = await redisClient.hGetAll(credentialKey(steamId));
  const stale = () => backfillError('stale_credential_job', 'Credential version has been replaced');
  if (!credentialVersion || credentials.version !== credentialVersion) throw stale();
  if (!credentials.auth_code || !SHARECODE_PATTERN.test(knownCode)) {
    throw backfillError('history_backfill_failed', 'History access and a starting code are required');
  }
  const authCode = decryptCredential(credentials.auth_code);
  const visited = new Set(visitedCodes);
  if (job.data.stopCode === undefined) {
    // Pin the live cursor before the first request. The scheduled scan may
    // advance it while this independent historical walk is running or retrying.
    const stopCode = SHARECODE_PATTERN.test(credentials.known_code) ? credentials.known_code : null;
    await job.updateData({ ...job.data, stopCode });
  }
  const { stopCode } = job.data;
  let current = job.data.cursor === undefined ? knownCode : job.data.cursor;
  await publishBackfillState(job, { stage: 'discovery', attempt: job.attemptsMade + 1, progress: 0 });

  while (current) {
    if (await redisClient.hGet(credentialKey(steamId), 'version') !== credentialVersion) throw stale();
    let next;
    try {
      next = await nextHistoryCode(steamId, authCode, current);
    } catch (error) {
      if (await redisClient.hGet(credentialKey(steamId), 'version') !== credentialVersion) throw stale();
      if (error.response?.status === 412) {
        throw backfillError(current === knownCode ? 'history_backfill_seed_invalid' : 'history_backfill_failed',
          'Steam rejected the historical match code');
      }
      throw error;
    }
    if (await redisClient.hGet(credentialKey(steamId), 'version') !== credentialVersion) throw stale();
    if (next === current || (next && visited.has(next))) {
      throw backfillError('history_backfill_failed', 'Steam returned a repeated sharecode');
    }
    // The supplied starting code is user input. Subsequent codes come from the
    // authenticated Steam history response for this account.
    if (!visited.has(current)) {
      await enqueueSharecode(steamId, current, 1, { checkOwner: current === knownCode });
      visited.add(current);
    }
    if (current === stopCode || !next) {
      current = null;
    } else {
      // This response already confirms the successor for this account. Queue
      // it now even if a later request for the following game fails.
      if (await redisClient.hGet(credentialKey(steamId), 'version') !== credentialVersion) throw stale();
      await enqueueSharecode(steamId, next, 1);
      visited.add(next);
      current = next === stopCode ? null : next;
    }
    // Only checkpoint after durable enqueue. A retry in between may enqueue
    // the same account/match again, which the shared queue deduplicates.
    await job.updateData({ ...job.data, cursor: current, visitedCodes: [...visited] });
  }
  const discovered = visited.size;
  await publishBackfillState(job, { stage: 'discovery_completed', progress: 100, discovered });
  return { discovered };
}

async function recoverRejectedCursor({ job, steamId, version, currentCode, authCode, priority, allowReplacement }) {
  const stale = () => backfillError('stale_credential_job', 'Configured credentials or cursor changed during discovery');
  const isCurrent = async () => {
    const [activeVersion, activeCode] = await Promise.all(['version', 'known_code'].map(
      field => redisClient.hGet(credentialKey(steamId), field),
    ));
    return activeVersion === version && activeCode === currentCode;
  };
  const accepted = allowReplacement && version ? await findReplacementSteamSeed({
    namespace: prefix, redis: redisClient, steamId, credentialVersion: version, rejectedCode: currentCode,
    isCurrent, nextCode: candidate => nextHistoryCode(steamId, authCode, candidate),
  }) : null;
  if (!accepted) {
    if (!await updateCredentialStatus(steamId, version, 'needs_credentials', 'steam_credentials_invalid', currentCode)) throw stale();
    await publishEvent(steamId, {
      job_id: String(job.id), stage: 'failed', progress: 100, error_code: 'steam_credentials_invalid',
    });
    throw backfillError('steam_credentials_invalid', 'Steam credentials or known code are invalid');
  }
  if (!await isCurrent()) throw stale();
  await enqueueSharecode(steamId, accepted.code, priority, { checkOwner: true });
  if (!await updateCredentialCursor(steamId, version, accepted.code, currentCode, true)) throw stale();
  return accepted;
}

async function runDiscovery(job) {
  if (job.name === 'history-backfill') return runHistoryBackfill(job);
  if (job.name === 'scan-users') {
    const users = await redisClient.sMembers(`${prefix}:users`);
    for (let offset = 0; offset < users.length; offset += 100) {
      const batch = users.slice(offset, offset + 100);
      await Promise.all(batch.map(async (steamId) => {
        const version = await redisClient.hGet(credentialKey(steamId), 'version');
        if (version) await triggerDiscovery(steamId, 100, version);
      }));
    }
    return { users: users.length };
  }

  const { steamId, priority = 0, credentialVersion } = job.data;
  const credentials = await redisClient.hGetAll(credentialKey(steamId));
  if (!credentials.auth_code || !credentials.known_code) {
    throw new UnrecoverableError('User credentials are not configured');
  }
  if (credentialVersion && credentials.version !== credentialVersion) {
    const staleJob = new UnrecoverableError('Credential version has been replaced');
    staleJob.pipelineCode = 'stale_credential_job';
    throw staleJob;
  }
  const effectiveCredentialVersion = credentialVersion || credentials.version;
  await job.updateData({
    ...job.data,
    credentialVersion: effectiveCredentialVersion,
  });
  await updateCredentialStatus(
    steamId,
    effectiveCredentialVersion,
    'discovering',
  );
  await publishEvent(steamId, {
    job_id: String(job.id),
    stage: 'discovery',
    attempt: job.attemptsMade + 1,
    progress: 0,
  });

  const authCode = decryptCredential(credentials.auth_code);
  let currentCode = credentials.known_code;
  let discovered = 0;
  let initialCode = credentials.initial_code;
  // Older accounts stored only the cursor. Every newer cursor was advanced
  // after enqueueing it, so a valid cursor with no job state is still pending.
  if (initialCode === undefined && effectiveCredentialVersion && SHARECODE_PATTERN.test(currentCode)
      && !await redisClient.hExists(stateKey(steamId), currentCode)) {
    initialCode = currentCode;
  }
  const seen = new Set([currentCode]);
  let checkedLocalHistory = false;
  let restored = 0;
  let recentHistory;
  let replacedCursor = false;

  while (discovered < 50) {
    let nextCode;
    try {
      nextCode = await nextHistoryCode(steamId, authCode, currentCode);
    } catch (error) {
      if (error.response?.status === 412) {
        const accepted = await recoverRejectedCursor({
          job, steamId, version: effectiveCredentialVersion, currentCode, authCode, priority,
          allowReplacement: Boolean(credentials.validated_at) && !replacedCursor,
        });
        currentCode = accepted.code;
        nextCode = accepted.successor;
        initialCode = null;
        replacedCursor = true;
        seen.clear();
        seen.add(currentCode);
      } else {
        if (error.response?.status === 429) error.pipelineCode = 'steam_rate_limited';
        if (error.response?.status === 503) error.pipelineCode = 'steam_unavailable';
        throw error;
      }
    }

    // Only import the supplied match after Steam validates history access.
    // Keep the marker until durable enqueue succeeds, so a retry cannot lose it.
    if (!checkedLocalHistory && effectiveCredentialVersion) {
      if (await redisClient.hGet(credentialKey(steamId), 'version') !== effectiveCredentialVersion) {
        const stale = new UnrecoverableError('Credential version has been replaced');
        stale.pipelineCode = 'stale_credential_job';
        throw stale;
      }
      try {
        restored = await recoverSteamHistory(steamId, currentCode);
      } catch {
        // The next authenticated scan retries local recovery independently of Valve's cursor.
        log('warn', 'steam_local_history_recovery_deferred', { job_id: String(job.id) });
      }
      if (!replacedCursor) {
        recentHistory = discoverRecentSteamHistory({
          namespace: prefix, redis: redisClient, steamId, credentialVersion: effectiveCredentialVersion,
          nextCode: code => nextHistoryCode(steamId, authCode, code),
          enqueue: triggerHistoryBackfill, isAccountedFor: isSharecodeAccountedFor,
        }).catch(() => log('warn', 'steam_recent_history_deferred', { job_id: String(job.id) }));
      }
      checkedLocalHistory = true;
    }
    if (initialCode && SHARECODE_PATTERN.test(initialCode)) {
      if (await redisClient.hGet(credentialKey(steamId), 'version') !== effectiveCredentialVersion) {
        const error = new UnrecoverableError('Credential version has been replaced');
        error.pipelineCode = 'stale_credential_job';
        throw error;
      }
      await enqueueSharecode(steamId, initialCode, priority, { checkOwner: true });
      await acknowledgeInitialMatch(steamId, effectiveCredentialVersion, initialCode);
      initialCode = null;
    }
    if (!nextCode) break;
    if (seen.has(nextCode)) throw new Error('Steam returned a repeated sharecode');
    seen.add(nextCode);
    if (
      effectiveCredentialVersion
      && await redisClient.hGet(credentialKey(steamId), 'version') !== effectiveCredentialVersion
    ) {
      const staleJob = new UnrecoverableError('Credential version has been replaced');
      staleJob.pipelineCode = 'stale_credential_job';
      throw staleJob;
    }

    await enqueueSharecode(steamId, nextCode, priority);
    if (!(await updateCredentialCursor(steamId, effectiveCredentialVersion, nextCode, currentCode))) {
      const staleJob = new UnrecoverableError('Credential version has been replaced');
      staleJob.pipelineCode = 'stale_credential_job';
      throw staleJob;
    }
    currentCode = nextCode;
    discovered += 1;
    await job.updateProgress({ discovered, cursor: nextCode.slice(-5) });
  }

  if (discovered === 0) {
    if (!await updateCredentialCursor(steamId, effectiveCredentialVersion, '', currentCode)) {
      throw backfillError('stale_credential_job', 'Configured credentials or cursor changed during discovery');
    }
  }
  if (await isReplayHttpAllowed(redisClient, prefix, steamId)) {
    // The Steam cursor can already be past a match that failed under HTTPS-only policy.
    for (const raw of await redisClient.hVals(stateKey(steamId))) {
      let state;
      try { state = JSON.parse(raw); } catch { continue; }
      if (state?.stage === 'failed' && state.error_code === 'cdn_tls_unavailable'
          && !state.http_fallback_checked && SHARECODE_PATTERN.test(state.sharecode)) {
        await enqueueSharecode(steamId, state.sharecode, priority, { checkOwner: state.check_owner === true });
      }
    }
  }
  await publishEvent(steamId, {
    job_id: String(job.id), stage: 'discovery_completed', progress: 100, discovered,
    ...(restored > 0 && { restored }),
  });
  await recentHistory;
  return { discovered };
}

function isTlsHandshakeFailure(message) {
  return typeof message === 'string' && /\b(?:ssl\/tls|sslv3|tlsv1(?:\.\d)?) alert handshake failure\b/i.test(message);
}

function noSecureReplayOrigin(httpFallbackChecked = false) {
  const error = new UnrecoverableError('Steam did not provide another reachable HTTPS replay server');
  error.pipelineCode = 'cdn_tls_unavailable';
  error.httpFallbackChecked = httpFallbackChecked;
  return error;
}

async function requireReplayHttpPermission(steamId) {
  if (await isReplayHttpAllowed(redisClient, prefix, steamId)) return;
  const error = new UnrecoverableError('Legacy replay HTTP is disabled for this account');
  error.pipelineCode = 'cdn_http_permission_required';
  throw error;
}

async function runResolve(job) {
  const { steamId, sharecode, refreshToken, urlRefreshAttempts = 0, failedTlsOrigins = [] } = job.data;
  const identity = jobIdentity(steamId, sharecode);
  const resolving = await setPipelineState(steamId, sharecode, {
    job_id: identity,
    stage: 'resolving',
    ...(job.data.checkOwner && { check_owner: true }),
    attempt: job.attemptsMade + 1,
  });
  if (!resolving) return { alreadyCompleted: true };
  const result = await resolveSharecode(sharecode, 2, Boolean(refreshToken));
  const checkOwner = job.data.checkOwner === true;
  if (checkOwner) assertReplayOwner(steamId, result.replayEvidence);
  const matchId = result.matchID.toString();
  const urls = [result.demoUrl, ...(result.alternateDemoUrls || [])];
  let demoUrl = urls.find(url => !failedTlsOrigins.includes(new URL(url).origin));
  let legacyGcUrl = false;
  if (!demoUrl) {
    const allowed = await isReplayHttpAllowed(redisClient, prefix, steamId);
    if (allowed && refreshToken && result.nativeHttpsCount === 0) {
      demoUrl = result.legacyGcDemoUrls?.find(url =>
        failedTlsOrigins.includes(`https://${new URL(url).host}`));
    }
    if (!demoUrl) throw noSecureReplayOrigin(allowed);
    if (!checkOwner) assertReplayOwner(steamId, result.replayEvidence);
    legacyGcUrl = true;
  }
  const downloadIdentity = urlRefreshAttempts > 0 ? `${identity}-refresh-${urlRefreshAttempts}` : identity;
  await downloadQueue.add(
    'download',
    {
      steamId,
      sharecode,
      matchId,
      demoUrl,
      ...(checkOwner && { checkOwner }),
      ...(legacyGcUrl && { legacyGcUrl }),
      ...((legacyGcUrl || checkOwner) && { replayEvidence: result.replayEvidence }),
      downloaderVersion: DEMO_DOWNLOADER_VERSION,
      matchDate: result.matchDate,
      matchDuration: result.matchDuration,
      mapName: result.mapName || 'unknown',
      urlRefreshAttempts,
      ...(job.data.cdnUrlRefreshed && { cdnUrlRefreshed: true }),
      failedTlsOrigins,
    },
    {
      attempts: config.downloadQueue.maxRetries,
      backoff: { type: 'exponential', delay: config.downloadQueue.retryBaseDelay, jitter: 0.5 },
      deduplication: { id: downloadIdentity },
    },
  );
  await setPipelineState(steamId, sharecode, {
    job_id: identity,
    match_id: matchId,
    stage: 'downloading',
    ...(checkOwner && { check_owner: true }),
    attempt: job.attemptsMade + 1,
  }, resolving);
  return { matchId };
}

async function runDownload(job) {
  if ((job.data.downloaderVersion ?? 0) < DEMO_DOWNLOADER_VERSION) {
    // Record the upgrade when the worker actually starts. A crash before
    // requeueing leaves a failed job eligible for the next recovery scan.
    await job.updateData({
      ...job.data,
      demoUrl: normalizeGcDemoUrl(job.data.demoUrl).href,
      downloaderVersion: DEMO_DOWNLOADER_VERSION,
    });
  }
  const {
    steamId,
    sharecode,
    matchId,
    demoUrl,
    urlRefreshAttempts = 0,
  } = job.data;
  const identity = jobIdentity(steamId, sharecode);
  const downloading = await setPipelineState(steamId, sharecode, {
    job_id: identity,
    match_id: matchId,
    stage: 'downloading',
    ...(job.data.checkOwner && { check_owner: true }),
    attempt: job.attemptsMade + 1,
  });
  if (!downloading) return { alreadyCompleted: true };

  try {
    const legacyGcUrl = job.data.legacyGcUrl === true;
    if (legacyGcUrl) await requireReplayHttpPermission(steamId);
    if (legacyGcUrl || job.data.checkOwner === true) assertReplayOwner(steamId, job.data.replayEvidence);
    const filePath = legacyGcUrl ? path.join(DEMOS_DIR, `http-${identity}.dem`) : demoFilePath(sharecode);
    const download = await downloadDemo(demoUrl, filePath, {
      legacyGcUrl,
      onProgress: (downloadedBytes) => {
        job.updateProgress({ stage: 'downloading', bytes: downloadedBytes }).catch(() => {});
        log('info', 'demo_download_progress', {
          job_id: identity,
          stage: 'downloading',
          bytes: downloadedBytes,
        });
      },
    });
    demoSizeBytes.observe(download.bytes);
    await analysisQueue.add(
      'analyze',
      {
        ...job.data,
        ...download,
        analyzerAuthVersion: ANALYZER_AUTH_VERSION,
        parserSchemaVersion: PARSER_SCHEMA_VERSION,
      },
      {
        attempts: 3,
        backoff: { type: 'exponential', delay: 5000, jitter: 0.5 },
        deduplication: { id: identity },
      },
    );
    await setPipelineState(steamId, sharecode, {
      job_id: identity,
      match_id: matchId,
      stage: 'analyzing',
      ...(job.data.checkOwner && { check_owner: true }),
      attempt: job.attemptsMade + 1,
      bytes: download.bytes,
    }, downloading);
    return download;
  } catch (error) {
    const failedHandshake = error.cdnOrigin && isTlsHandshakeFailure(error.message);
    if (failedHandshake || [403, 404, 410].includes(error.statusCode)) {
      // Older jobs only counted refreshes. A failed TLS origin identifies a
      // transport retry, which must not spend the one refresh for a missing file.
      const cdnUrlRefreshed = job.data.cdnUrlRefreshed ??
        (urlRefreshAttempts > 0 && !job.data.failedTlsOrigins?.length);
      if (failedHandshake ? urlRefreshAttempts - Number(cdnUrlRefreshed) >= 2 : cdnUrlRefreshed) {
        if (failedHandshake) throw noSecureReplayOrigin(await isReplayHttpAllowed(redisClient, prefix, steamId));
        const unavailable = new UnrecoverableError('Steam CDN remains unavailable after refreshing its URL');
        unavailable.pipelineCode = 'cdn_url_unavailable';
        throw unavailable;
      }
      const failedTlsOrigins = new Set(job.data.failedTlsOrigins || []);
      if (failedHandshake) {
        failedTlsOrigins.add(new URL(job.data.demoUrl).origin);
        failedTlsOrigins.add(error.cdnOrigin);
      }
      await setPipelineState(steamId, sharecode, {
        job_id: identity,
        match_id: matchId,
        stage: 'retry_wait',
        ...(job.data.checkOwner && { check_owner: true }),
        error_code: failedHandshake ? 'cdn_tls_handshake_failed' : 'cdn_url_expired',
      });
      await resolveQueue.add(
        'resolve',
        {
          steamId,
          sharecode,
          refreshToken: Date.now().toString(),
          ...(job.data.checkOwner === true && { checkOwner: true }),
          urlRefreshAttempts: urlRefreshAttempts + 1,
          cdnUrlRefreshed: cdnUrlRefreshed || !failedHandshake,
          failedTlsOrigins: [...failedTlsOrigins],
          resolverVersion: GC_RESOLVER_VERSION,
        },
        {
          priority: 1,
          attempts: 4,
          backoff: { type: 'exponential', delay: 2000, jitter: 0.5 },
          deduplication: { id: `${identity}-refresh-${urlRefreshAttempts + 1}` },
        },
      );
      return { requeued: true };
    }
    throw error;
  }
}

async function submitAnalysis(pathAndQuery, payload) {
  const body = Buffer.from(payload);
  for (let attempt = 0; ; attempt += 1) {
    try {
      return await axios.post(`${config.services.goService}${pathAndQuery}`, payload, {
        timeout: config.http.goTimeout,
        maxRedirects: 0,
        headers: {
          ...buildServiceHeaders('POST', pathAndQuery, body),
          'Content-Type': 'application/json',
        },
        transformRequest: [(data) => data],
      });
    } catch (error) {
      // On dual-stack localhost Node may wrap the IPv4/IPv6 failures together.
      // Retry only when no connection reached the analyzer.
      const failures = error.cause?.errors ?? error.errors;
      const refused = Array.isArray(failures) && failures.length
        ? (!error.code || error.code === 'ECONNREFUSED') && failures.every(failure => failure?.code === 'ECONNREFUSED')
        : (error.code ?? error.cause?.code) === 'ECONNREFUSED';
      if (error.response || !refused || attempt >= ANALYZER_CONNECT_RETRY_MS.length) throw error;
      await new Promise(resolve => setTimeout(resolve, ANALYZER_CONNECT_RETRY_MS[attempt]));
    }
  }
}

async function runAnalysis(job) {
  const {
    steamId,
    sharecode,
    matchId,
    matchDate,
    matchDuration,
    mapName,
    filePath,
    checksum,
    bytes,
    parserSchemaVersion,
  } = job.data;
  const identity = jobIdentity(steamId, sharecode);
  // A queued job can predate this worker. Record the contract of this attempt,
  // rather than asking the current analyzer to produce an obsolete schema.
  if (parserSchemaVersion !== PARSER_SCHEMA_VERSION) {
    await job.updateData({ ...job.data, parserSchemaVersion: PARSER_SCHEMA_VERSION });
  }
  await setPipelineState(steamId, sharecode, {
    job_id: identity,
    match_id: matchId,
    stage: 'analyzing',
    ...(job.data.checkOwner && { check_owner: true }),
    attempt: job.attemptsMade + 1,
    bytes,
  });

  const legacyGcUrl = job.data.legacyGcUrl === true;
  let catalogId = matchId;
  if (legacyGcUrl) {
    await requireReplayHttpPermission(steamId);
    assertReplayOwner(steamId, job.data.replayEvidence);
    // Go publishes by match_id. Isolate these bytes from every other account
    // and from canonical Steam IDs, even when comparing the roster later fails.
    const fingerprint = crypto.createHash('sha256').update(`${identity}:${checksum}`).digest('hex');
    catalogId = `http-${fingerprint.slice(0, 32)}`;
  }
  const pathAndQuery = '/process-demo';
  const payload = JSON.stringify({
    demo_path: filePath,
    steam_id: steamId,
    match_id: catalogId,
    match_date: matchDate,
    match_duration: matchDuration,
    checksum,
    parser_schema_version: PARSER_SCHEMA_VERSION,
    job_id: identity,
    ...(legacyGcUrl && { source: 'steam_gc_http', source_endpoint: new URL(job.data.demoUrl).origin }),
  });
  const response = await submitAnalysis(pathAndQuery, payload);
  if (response.data?.status !== 'success') {
    throw new Error('Go analyzer returned an incomplete result');
  }
  if (legacyGcUrl) {
    await verifyReplayMembership({ matchId: catalogId, steamId, checksum, evidence: job.data.replayEvidence });
    await requireReplayHttpPermission(steamId);
  }

  const processed = {
    match_id: catalogId,
    ...(legacyGcUrl && { steam_match_id: matchId, transport: 'http' }),
    steam_id: steamId,
    map_name: mapName,
    date: matchDate,
    duration: matchDuration,
    checksum,
    processed_at: new Date().toISOString(),
  };
  recordSteamImport(prefix, { steamId, identity, matchId: catalogId, checksum, matchDate });
  await redisClient.multi()
    .hSet(`${prefix}:matches`, catalogId, JSON.stringify(processed))
    .zAdd(`${prefix}:user:${steamId}:processed`, {
      score: Date.parse(matchDate) || 0,
      value: catalogId,
    })
    .del(`${prefix}:dashboard-stats:${steamId}`)
    .exec();
  await setPipelineState(steamId, sharecode, {
    job_id: identity,
    match_id: catalogId,
    ...(legacyGcUrl && { transport: 'http' }),
    stage: 'completed',
    attempt: job.attemptsMade + 1,
    bytes,
  });
  return processed;
}

function attachWorkerEvents(worker, stage) {
  worker.on('active', () => activeJobs.inc({ stage }));
  worker.on('completed', () => {
    activeJobs.dec({ stage });
    jobsTotal.inc({ stage, result: 'completed' });
  });
  worker.on('failed', (job, error) => {
    activeJobs.dec({ stage });
    jobsTotal.inc({ stage, result: 'failed' });
    const isTerminal = error instanceof UnrecoverableError
      || job.attemptsMade >= (job.opts.attempts || 1);
    if (stage === 'discovery' && job?.data?.steamId) {
      if (job.name === 'history-backfill') {
        publishBackfillState(job, {
          stage: isTerminal ? 'failed' : 'retry_wait', progress: isTerminal ? 100 : 0,
          attempt: job.attemptsMade, error_code: error.pipelineCode === 'history_backfill_seed_invalid'
            ? error.pipelineCode : 'history_backfill_failed',
        }).catch(() => {});
        return;
      }
      if (
        error.pipelineCode !== 'steam_credentials_invalid'
        && error.pipelineCode !== 'stale_credential_job'
      ) {
        const status = isTerminal ? 'discovery_failed' : 'retry_wait';
        const errorCode = error.pipelineCode || error.name || 'pipeline_error';
        updateCredentialStatus(
          job.data.steamId,
          job.data.credentialVersion,
          status,
          errorCode,
        ).then((updated) => {
          if (!updated) return;
          return publishEvent(job.data.steamId, {
            job_id: String(job.id),
            stage: status,
            attempt: job.attemptsMade,
            progress: isTerminal ? 100 : 0,
            error_code: errorCode,
          });
        }).catch(() => {});
      }
      return;
    }
    if (!job?.data?.steamId || !job?.data?.sharecode) return;
    setPipelineState(job.data.steamId, job.data.sharecode, {
      job_id: jobIdentity(job.data.steamId, job.data.sharecode),
      match_id: job.data.matchId,
      stage: isTerminal ? 'failed' : 'retry_wait',
      failed_stage: stage,
      attempt: job.attemptsMade,
      error_code: error.pipelineCode || error.name || 'pipeline_error',
      ...(job.data.checkOwner === true && { check_owner: true }),
      ...(error.httpFallbackChecked && { http_fallback_checked: true }),
    }).catch(() => {});
  });
}

function timedProcessor(stage, processor) {
  return async (job) => {
    queueWaitDuration.observe(
      { stage },
      Math.max(0, (Date.now() - job.timestamp) / 1000),
    );
    if (job.attemptsMade > 0) {
      retriesTotal.inc({ stage });
    }
    const end = stageDuration.startTimer({ stage });
    const logicalJobId = job.data?.steamId && job.data?.sharecode
      ? jobIdentity(job.data.steamId, job.data.sharecode)
      : job.id;
    log('info', 'pipeline_stage_started', {
      job_id: logicalJobId,
      stage,
      attempt: job.attemptsMade + 1,
    });
    try {
      const result = await processor(job);
      end({ result: 'success' });
      log('info', 'pipeline_stage_completed', { job_id: logicalJobId, stage });
      return result;
    } catch (error) {
      end({ result: 'error' });
      log('error', 'pipeline_stage_failed', {
        job_id: logicalJobId,
        stage,
        error_code: error.pipelineCode || error.name || 'pipeline_error',
      });
      throw error;
    }
  };
}

async function triggerDiscovery(steamId, priority = 100, credentialVersion) {
  const version = credentialVersion || await redisClient.hGet(credentialKey(steamId), 'version');
  const job = await discoveryQueue.add(
    'discover-user',
    { steamId, priority, credentialVersion: version },
    {
      priority,
      attempts: 4,
      backoff: { type: 'exponential', delay: 5000, jitter: 0.5 },
      deduplication: { id: version ? `${steamId}-${version}` : steamId },
    },
  );
  return { status: 'queued', discovery_job_id: job.id };
}

async function triggerHistoryBackfill(steamId, knownCode, credentialVersion) {
  const job = await discoveryQueue.add(
    'history-backfill', { steamId, knownCode, credentialVersion },
    {
      priority: 1, attempts: 4, backoff: { type: 'exponential', delay: 5000, jitter: 0.5 },
      deduplication: { id: `history-${jobIdentity(steamId, credentialVersion + ':' + knownCode)}` },
    },
  );
  return { status: 'queued', discovery_job_id: job.id };
}

async function getPipelineStatus(steamId) {
  const [credentialsExist, credentialStatus, validatedAt, rawStates] = await Promise.all([
    redisClient.exists(credentialKey(steamId)),
    redisClient.hGet(credentialKey(steamId), 'status'),
    redisClient.hGet(credentialKey(steamId), 'validated_at'),
    redisClient.hGetAll(stateKey(steamId)),
  ]);
  const discoveryErrorCode = credentialsExist > 0
    ? await redisClient.hGet(credentialKey(steamId), 'discovery_error_code')
    : null;
  const jobs = Object.values(rawStates)
    .flatMap((value) => {
      try {
        return [JSON.parse(value)];
      } catch {
        return [];
      }
    })
    .sort((a, b) => b.updated_at.localeCompare(a.updated_at));
  const counts = jobs.reduce((result, item) => {
    result[item.stage] = (result[item.stage] || 0) + 1;
    return result;
  }, {});
  return {
    configured: credentialsExist > 0 && (
      credentialStatus === 'configured'
      || Boolean(validatedAt) && !['needs_credentials', 'pending_validation'].includes(credentialStatus)
    ),
    credential_status: credentialStatus || 'missing',
    discovery_error_code: discoveryErrorCode || null,
    counts,
    jobs: jobs.slice(0, 25),
  };
}

async function recoverLegacyGcFailures() {
  const failedJobs = await resolveQueue.getJobs(['failed'], 0, 9999);
  let recovered = 0;
  for (const job of failedJobs) {
    if (
      job.data.resolverVersion
      || job.failedReason !== 'Steam GC did not return a demo URL'
    ) {
      continue;
    }

    await setPipelineState(job.data.steamId, job.data.sharecode, {
      job_id: jobIdentity(job.data.steamId, job.data.sharecode),
      stage: 'retry_wait',
      attempt: job.attemptsMade,
      error_code: 'resolver_upgrade_retry',
    });
    await job.updateData({
      ...job.data,
      resolverVersion: GC_RESOLVER_VERSION,
    });
    await job.retry('failed', {
      resetAttemptsMade: true,
      resetAttemptsStarted: true,
    });
    recovered += 1;
  }
  return recovered;
}

async function recoverTlsUpgradeFailures() {
  const failedJobs = await downloadQueue.getJobs(['failed'], 0, 9999);
  let recovered = 0;
  for (const job of failedJobs) {
    const reason = job.failedReason || '';
    const legacyTlsFailure = !job.data.downloaderVersion
      && reason.includes('SSL routines:ssl3_read_bytes') && !/certificat|unknown ca/i.test(reason);
    const v2HandshakeFailure = job.data.downloaderVersion === 2 && isTlsHandshakeFailure(reason);
    if (!legacyTlsFailure && !v2HandshakeFailure) continue;

    await setPipelineState(job.data.steamId, job.data.sharecode, {
      job_id: jobIdentity(job.data.steamId, job.data.sharecode),
      match_id: job.data.matchId,
      stage: 'retry_wait',
      attempt: job.attemptsMade,
      error_code: 'downloader_transport_upgrade',
    });
    await job.retry('failed', {
      resetAttemptsMade: true,
      resetAttemptsStarted: true,
    });
    recovered += 1;
  }
  return recovered;
}

async function recoverServiceAuthFailures() {
  const failedJobs = await analysisQueue.getJobs(['failed'], 0, 9999);
  let recovered = 0;
  for (const job of failedJobs) {
    if (
      job.data.analyzerAuthVersion
      || job.failedReason !== 'Request failed with status code 503'
    ) {
      continue;
    }

    await job.updateData({
      ...job.data,
      analyzerAuthVersion: ANALYZER_AUTH_VERSION,
    });
    await job.retry('failed', {
      resetAttemptsMade: true,
      resetAttemptsStarted: true,
    });
    await setPipelineState(job.data.steamId, job.data.sharecode, {
      job_id: jobIdentity(job.data.steamId, job.data.sharecode),
      match_id: job.data.matchId,
      stage: 'retry_wait',
      attempt: job.attemptsMade,
      error_code: 'service_auth_upgrade',
    });
    recovered += 1;
  }
  return recovered;
}

async function recoverParserUpgradeFailures() {
  const failedJobs = await analysisQueue.getJobs(['failed'], 0, 9999);
  let recovered = 0;
  for (const job of failedJobs) {
    if (
      job.data.parserSchemaVersion === PARSER_SCHEMA_VERSION
      || job.failedReason !== 'Request failed with status code 422'
    ) {
      continue;
    }

    await job.updateData({
      ...job.data,
      parserSchemaVersion: PARSER_SCHEMA_VERSION,
    });
    await job.retry('failed', {
      resetAttemptsMade: true,
      resetAttemptsStarted: true,
    });
    await setPipelineState(job.data.steamId, job.data.sharecode, {
      job_id: jobIdentity(job.data.steamId, job.data.sharecode),
      match_id: job.data.matchId,
      stage: 'retry_wait',
      attempt: job.attemptsMade,
      error_code: 'parser_upgrade',
    });
    recovered += 1;
  }
  return recovered;
}

async function startPipelineV2() {
  if (isStarted || !config.pipelineV2Enabled) return;
  isStarted = true;
  try {
    await cleanupPartialDownloads(DEMOS_DIR);
    const recovered = await recoverLegacyGcFailures();
    if (recovered > 0) {
      log('info', 'legacy_gc_jobs_recovered', { count: recovered });
    }
    const recoveredDownloads = await recoverTlsUpgradeFailures();
    if (recoveredDownloads > 0) {
      log('info', 'legacy_download_jobs_recovered', { count: recoveredDownloads });
    }
    const recoveredAnalyses = await recoverServiceAuthFailures();
    if (recoveredAnalyses > 0) {
      log('info', 'legacy_analysis_jobs_recovered', { count: recoveredAnalyses });
    }
    const recoveredParses = await recoverParserUpgradeFailures();
    if (recoveredParses > 0) {
      log('info', 'legacy_parser_jobs_recovered', { count: recoveredParses });
    }

    const definitions = [
      [discoveryQueue.name, 'discovery', runDiscovery, { concurrency: 2 }],
      [resolveQueue.name, 'resolving', runResolve, { concurrency: config.gcQueue.concurrency }],
      [downloadQueue.name, 'downloading', runDownload, { concurrency: config.downloadQueue.concurrency }],
      [analysisQueue.name, 'analyzing', runAnalysis, { concurrency: config.goQueue.concurrency }],
    ];
    workers = definitions.map(([name, stage, processor, options]) => {
      const worker = new Worker(name, timedProcessor(stage, processor), {
        ...queueOptions,
        ...options,
      });
      attachWorkerEvents(worker, stage);
      return worker;
    });

    if (config.cron.enabled) {
      await discoveryQueue.upsertJobScheduler(
        'match-discovery',
        { pattern: config.cron.interval },
        { name: 'scan-users', data: {} },
      );
    }
  } catch (error) {
    isStarted = false;
    throw error;
  }
}

async function stopPipelineV2() {
  const gracefulClose = Promise.all(workers.map((worker) => worker.close())).then(() => true);
  const closedGracefully = await Promise.race([
    gracefulClose,
    new Promise((resolve) => setTimeout(() => resolve(false), 60000)),
  ]);
  if (!closedGracefully) {
    await Promise.all(workers.map((worker) => worker.close(true)));
  }
  await Promise.all([
    discoveryQueue.close(),
    resolveQueue.close(),
    downloadQueue.close(),
    analysisQueue.close(),
  ]);
  await connection.quit();
  workers = [];
  isStarted = false;
}

function isPipelineReady() {
  return isStarted && workers.every((worker) => worker.isRunning());
}

module.exports = {
  eventKey,
  getPipelineStatus,
  isPipelineReady,
  metricsRegistry,
  startPipelineV2,
  stopPipelineV2,
  triggerDiscovery,
  triggerHistoryBackfill,
  testHooks: {
    enqueueSharecode,
    isSharecodeAccountedFor,
    attachWorkerEvents,
    discoveryQueue,
    downloadQueue,
    analysisQueue,
    recoverLegacyGcFailures,
    recoverParserUpgradeFailures,
    recoverServiceAuthFailures,
    recoverTlsUpgradeFailures,
    resolveQueue,
    runAnalysis,
    runDiscovery,
    runDownload,
    runResolve,
  },
};
