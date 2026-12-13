/** Offline diagnostic materialization. No episode selection, model or promotion. */
import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import assert from 'node:assert/strict';

const MIB = 1024 ** 2;
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const sha = data => createHash('sha256').update(data).digest('hex');
const requireCondition = (ok, message) => { if (!ok) throw Error(message); };
const within = (root, target) => { const rel = path.relative(root, target); return rel !== '' && !rel.startsWith('..') && !path.isAbsolute(rel); };

async function checkedPath(input) {
  const absolute = path.resolve(input);
  let current = absolute;
  for (;;) {
    const info = await fs.lstat(current);
    requireCondition(!info.isSymbolicLink(), 'link/reparse path rejected');
    requireCondition(path.relative(current, await fs.realpath(current)) === '', 'redirected path rejected');
    if (current === path.dirname(current)) break;
    current = path.dirname(current);
  }
  return absolute;
}

export async function requireEmptyTemporaryDirectory(input) {
  const target = await checkedPath(input), temp = await fs.realpath(os.tmpdir());
  requireCondition(within(temp, target) && (await fs.lstat(target)).isDirectory(), 'dedicated TEMP output required');
  requireCondition((await fs.readdir(target)).length === 0, 'output occupied; no overwrites');
  return target;
}

export async function assertOutputIdentity(output, identity) {
  await checkedPath(output);
  const current = await fs.lstat(output);
  requireCondition(current.isDirectory() && current.dev === identity.dev && current.ino === identity.ino
    && current.birthtimeMs === identity.birthtimeMs, 'output identity changed');
}

export async function readPinnedJSON(input, expected, maximum, budget = {bytes: 0, deadline: Date.now() + 1800_000}) {
  requireCondition(/^[a-f0-9]{64}$/.test(expected), 'SHA-256 pin required');
  const source = await checkedPath(input);
  const handle = await fs.open(source, 'r');
  try {
    const before = await handle.stat();
    requireCondition(before.isFile() && before.size <= maximum, 'source size/type rejected');
    requireCondition(budget.bytes + before.size <= 2048 * MIB, 'JSON read budget exceeded');
    const chunks = [], hash = createHash('sha256');
    let size = 0;
    for await (const chunk of handle.createReadStream({autoClose: false, highWaterMark: MIB})) {
      size += chunk.length;
      budget.bytes += chunk.length;
      requireCondition(Date.now() <= budget.deadline, 'cooperative deadline exceeded');
      requireCondition(budget.bytes <= 2048 * MIB, 'JSON read budget exceeded');
      requireCondition(size <= maximum, 'source grew beyond limit');
      hash.update(chunk); chunks.push(chunk);
    }
    const after = await handle.stat(), linked = await fs.stat(await checkedPath(source));
    requireCondition(before.size === size && before.size === after.size && before.mtimeMs === after.mtimeMs && before.ctimeMs === after.ctimeMs
      && linked.ino === after.ino && linked.dev === after.dev && linked.size === size, 'source changed while reading');
    requireCondition(hash.digest('hex') === expected, 'source SHA-256 differs');
    return {data: JSON.parse(Buffer.concat(chunks).toString('utf8')), bytes: size};
  } finally { await handle.close(); }
}

export function nativeSampleTicks(frames, rate, maximum = 4096) {
  requireCondition(Number.isFinite(rate) && rate > 0 && frames.length > 0, 'native frames/rate required');
  const ticks = []; let previous = -Infinity;
  for (const frame of frames) {
    requireCondition(Number.isInteger(frame.tick) && frame.tick > previous, 'unordered/duplicate native frames');
    previous = frame.tick;
    if (ticks.length === 0 || frame.tick - ticks.at(-1) >= rate) ticks.push(frame.tick);
  }
  // The final boundary is retained even when its gap is shorter than one second.
  if (ticks.at(-1) !== frames.at(-1).tick) ticks.push(frames.at(-1).tick);
  requireCondition(ticks.length <= maximum, 'sample limit exceeded');
  return ticks;
}

export function compactView(view) {
  return Object.fromEntries(['schema_id', 'round', 'place_reference_id', 'side', 'tick', 'availability_tick',
    'information', 'utility_information', 'sound_information', 'frame', 'deaths', 'events', 'vision_status', 'uncertainty']
    .filter(key => Object.hasOwn(view, key)).map(key => [key, view[key]]));
}

// Remove dated rows from every raw facet before normalization. Future summary
// fields are observer metadata, not inputs to the causal packet.
export function rawPrefix(raw, cut) {
  const visit = value => {
    if (Array.isArray(value)) return value.filter(row => !row || typeof row !== 'object'
      || ((!Number.isFinite(row.tick) || row.tick <= cut) && (!Number.isFinite(row.availability_tick) || row.availability_tick <= cut))).map(visit);
    if (!value || typeof value !== 'object') return value;
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, visit(item)]));
  };
  const prefix = visit(raw);
  for (const field of ['winner', 'score', 'end_reason', 'duration', 'end_time']) delete prefix[field];
  prefix.end_tick = cut;
  return prefix;
}

export function requireWriteAndReadBudget(size, budget) {
  requireCondition(size <= 64 * MIB && budget.bytes + budget.reservedReaderBytes + 2 * size <= 2048 * MIB,
    'JSON output and subsequent reader budget exceeded');
}

export async function writeNew(output, name, value, budget) {
  await assertOutputIdentity(output, budget.outputIdentity);
  const bytes = Buffer.from(JSON.stringify(value) + '\n');
  requireWriteAndReadBudget(bytes.length, budget);
  requireCondition(Date.now() <= budget.deadline, 'cooperative deadline exceeded');
  await fs.writeFile(path.join(output, name), bytes, {flag: 'wx'});
  budget.bytes += bytes.length;
  budget.reservedReaderBytes += bytes.length;
  return {path: name, bytes: bytes.length, sha256: sha(bytes)};
}

export function projectRound(raw, metadata, runtime) {
  const round = runtime.normalizeRound(raw);
  const project = runtime.createTeamReplayProjector(round, 'T', null, metadata, 'calculated',
    {information: true, utilityInformation: true, soundInformation: true});
  requireCondition(typeof project === 'function', 'projection unavailable');
  return {round, project: tick => {
    const view = compactView(project(tick));
    requireCondition(view.schema_id === 'stratai.team_replay_projection@11' && view.tick === tick, 'native @11 projection required');
    return view;
  }};
}

export async function loadProjectionRuntime(output, budget) {
  const require = createRequire(path.join(ROOT, 'frontend/package.json'));
  const {build} = await import(pathToFileURL(require.resolve('vite')));
  await assertOutputIdentity(output, budget.outputIdentity);
  const buildResult = await build({root: path.join(ROOT, 'frontend'), configFile: false, publicDir: false, logLevel: 'warn',
    build: {outDir: path.join(output, 'runtime'), emptyOutDir: false, minify: false,
      lib: {entry: path.join(ROOT, 'scripts/replay-development-entry.js'), formats: ['es'], fileName: () => 'projection.mjs'}}});
  const built = Array.isArray(buildResult) ? buildResult : [buildResult];
  const dependencyPaths = [...new Set(built.flatMap(result => result.output.filter(row => row.type === 'chunk').flatMap(row => Object.keys(row.modules))))];
  const dependencies = {};
  for (const file of dependencyPaths.sort()) {
    requireCondition(path.isAbsolute(file) && within(ROOT, file), 'unexpected bundled dependency');
    dependencies[path.relative(ROOT, file).replaceAll('\\', '/')] = sha(await fs.readFile(file));
  }
  const runtime = await import(pathToFileURL(path.join(output, 'runtime/projection.mjs')));
  return {runtime, dependencies};
}

export async function materialize({source, output, replayHash, demoHash, priorJSONBytes = 0, sampleIntervalSeconds = 2}) {
  // All destination checks precede source reads and Vite build.
  output = await requireEmptyTemporaryDirectory(output);
  requireCondition(/^[a-f0-9]{64}$/.test(demoHash), 'demo pin required');
  requireCondition(Number.isSafeInteger(priorJSONBytes) && priorJSONBytes >= 0 && priorJSONBytes < 2048 * MIB, 'invalid carried JSON budget');
  requireCondition(Number.isInteger(sampleIntervalSeconds) && sampleIntervalSeconds >= 1 && sampleIntervalSeconds <= 60, 'invalid technical sample interval');
  const started = Date.now(), budget = {bytes: priorJSONBytes, reservedReaderBytes: 0, deadline: started + 1800_000, outputIdentity: await fs.lstat(output)};
  try {
  const {data: replay, bytes} = await readPinnedJSON(source, replayHash, 512 * MIB, budget);
  requireCondition(replay.metadata?.match_id === 'demo-' + demoHash.slice(0, 20)
    && replay.metadata.map_name === 'de_mirage', 'approved aliased development source required');
  const rate = replay.metadata.tick_rate;
  requireCondition(Number.isFinite(rate) && rate > 0 && Array.isArray(replay.rounds)
    && replay.rounds.length > 0 && replay.rounds.length <= 64, 'round/rate limit rejected');
  const frameCount = replay.rounds.reduce((total, round) => total + (round.frames?.length || 0), 0);
  requireCondition(frameCount > 0 && frameCount <= 200000, 'frame limit exceeded');
  const {runtime, dependencies} = await loadProjectionRuntime(output, budget);
  const rounds = [], identities = new Set();
  for (const raw of replay.rounds) {
    requireCondition(Number.isInteger(raw.round) && !identities.has(raw.round), 'duplicate/invalid round identity');
    identities.add(raw.round);
    requireCondition(Date.now() <= budget.deadline, 'cooperative deadline exceeded');
    const {round, project} = projectRound(raw, replay.metadata, runtime);
    const ticks = nativeSampleTicks(round.frames, rate * sampleIntervalSeconds);
    const nativeByTick = new Map(raw.frames.map(frame => [frame.tick, frame]));
    const views = [], phases = {}, counts = {own_player_snapshots: 0, calculated_enemy_contacts: 0, events_in_views: 0, sound_observations_in_views: 0};
    for (const tick of ticks) {
      requireCondition(Date.now() <= budget.deadline, 'cooperative deadline exceeded');
      const view = project(tick), native = nativeByTick.get(tick);
      for (const player of native.players || []) {
        requireCondition(/^([1-9]|10)$/.test(String(player.steam_id)) && player.name === `P${String(player.steam_id).padStart(2, '0')}`, 'nonlocal raw participant');
      }
      const own = view.frame.players.filter(player => player.team === 'T');
      const nativeOwn = native.players.filter(player => player.team === 'T');
      assert.deepEqual(own.map(player => String(player.steam_id)).sort(), nativeOwn.map(player => String(player.steam_id)).sort());
      for (const player of own) {
        const actual = nativeOwn.find(row => String(row.steam_id) === String(player.steam_id));
        for (const key of ['x', 'y', 'z', 'money', 'armor']) assert.equal(player[key], actual[key], `native ${key} differs`);
      }
      counts.own_player_snapshots += own.length;
      counts.calculated_enemy_contacts += view.frame.players.length - own.length;
      counts.events_in_views += view.events.length;
      counts.sound_observations_in_views += view.sound_information.observations.length;
      const phase = view.frame.round_context.phase;
      phases[phase] = (phases[phase] || 0) + 1;
      views.push(view);
    }
    // Two internal cuts per round; compare original vs raw-truncated and raw
    // oracle mutation. The prefix is normalized independently each time.
    const probes = [];
    for (const index of [...new Set([Math.floor((ticks.length - 1) / 3), Math.floor(2 * (ticks.length - 1) / 3)])]) {
      const cut = ticks[index], expected = views[index];
      const truncated = projectRound(rawPrefix(raw, cut), replay.metadata, runtime).project(cut);
      assert.deepEqual(truncated, expected, `future truncation changed round ${raw.round} at ${cut}`);
      const mutated = {...raw, winner: 'UNTRUSTED_FUTURE', end_tick: round.end_tick + 100000, score: {T: 999, CT: 999},
        frames: raw.frames.map(frame => frame.tick <= cut ? frame : {...frame, players: frame.players.map(player => ({...player, x: -999999, health: 0}))})};
      assert.deepEqual(projectRound(mutated, replay.metadata, runtime).project(cut), expected, 'future mutation changed prefix');
      probes.push({cut_tick: cut, raw_truncation_invariant: true, future_oracle_mutation_invariant: true});
    }
    const packet = {schema_id: 'stratai.replay_context_input@9', map_name: 'de_mirage',
      place_reference_id: views[0].place_reference_id, side: 'T', tick_rate: rate,
      start_tick: round.start_tick, cut_tick: ticks.at(-1), views};
    const artifact = await writeNew(output, `round-${String(raw.round).padStart(3, '0')}.json`, packet, budget);
    rounds.push({round: raw.round, native_frames: raw.frames.length, views: views.length, start_tick: packet.start_tick,
      cut_tick: packet.cut_tick, phases, counts, probes, artifact});
  }
  const receipt = {format: 'stratai.replay_development_materialization@1', development_only: true, episodes_selected: false,
    prior_JSON_bytes: priorJSONBytes,
    source: {sha256: replayHash, bytes}, demo_sha256: demoHash, input_contract: 'stratai.replay_context_input@9',
    projection_contract: 'stratai.team_replay_projection@11', sampling: {minimum_gap_ticks: rate * sampleIntervalSeconds,
      minimum_gap_seconds: sampleIntervalSeconds, boundaries: 'first/last native; final gap may be shorter'},
    native_frames: frameCount, tick_rate: rate, rounds, dependencies,
    runtime_sha256: sha(await fs.readFile(path.join(output, 'runtime/projection.mjs'))),
    elapsed_seconds: (Date.now() - started) / 1000, JSON_bytes_read_and_written_before_receipt: budget.bytes,
    reserved_subsequent_packet_read_bytes: budget.reservedReaderBytes,
    training_allowed: false, independent_evaluation: false, product_supported: false};
  const manifest = await writeNew(output, 'materialization.json', receipt, budget);
  return {...receipt, materialization: manifest, JSON_bytes_read_and_written: budget.bytes, reserved_subsequent_read_bytes: budget.reservedReaderBytes};
  } catch (error) {
    error.audit = {JSON_bytes_read_and_written: budget.bytes, elapsed_seconds: (Date.now() - started) / 1000};
    throw error;
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const {values} = parseArgs({options: {source: {type: 'string'}, output: {type: 'string'}, 'replay-sha256': {type: 'string'}, 'demo-sha256': {type: 'string'}, 'prior-json-bytes': {type: 'string', default: '0'}, 'sample-interval-seconds': {type: 'string', default: '2'}}});
  try {
    const receipt = await materialize({source: values.source, output: values.output, replayHash: values['replay-sha256'], demoHash: values['demo-sha256'], priorJSONBytes: Number(values['prior-json-bytes']), sampleIntervalSeconds: Number(values['sample-interval-seconds'])});
    console.log(JSON.stringify({ok: true, rounds: receipt.rounds.length, views: receipt.rounds.reduce((n, r) => n + r.views, 0),
      materialization: receipt.materialization, JSON_bytes_read_and_written: receipt.JSON_bytes_read_and_written,
      reserved_subsequent_read_bytes: receipt.reserved_subsequent_read_bytes, elapsed_seconds: receipt.elapsed_seconds}));
  } catch (error) { console.error(JSON.stringify({ok: false, reason: error.message, ...error.audit})); process.exitCode = 1; }
}
