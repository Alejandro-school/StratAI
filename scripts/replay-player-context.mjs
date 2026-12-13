/** Compile one pinned native round at a causal cut. No parser, model or promotion. */
import fs from 'node:fs/promises';
import path from 'node:path';
import {parseArgs} from 'node:util';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {loadProjectionRuntime, rawPrefix, requireEmptyTemporaryDirectory,
  readPinnedJSON, writeNew} from './replay-development.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const sha = value => createHash('sha256').update(value).digest('hex');
const requireCondition = (condition, reason) => { if (!condition) throw new Error(reason); };
const own = (object, key) => Object.hasOwn(object, key);

async function checkDependencies(dependencies) {
  requireCondition(dependencies && typeof dependencies === 'object' && Object.keys(dependencies).length,
    'runtime dependency pins required');
  for (const [relative, pin] of Object.entries(dependencies)) {
    const file = path.resolve(ROOT, relative), resolved = await fs.realpath(file);
    const inside = path.relative(ROOT, resolved);
    requireCondition(!path.isAbsolute(relative) && inside !== '' && !inside.startsWith('..')
      && !path.isAbsolute(inside) && /^[a-f0-9]{64}$/.test(pin)
      && sha(await fs.readFile(resolved)) === pin, 'runtime dependency pin differs');
  }
}

export async function projectPlayerContext({source, sourceHash, tick, output, targetId, sourceAlias, participantRef},
  {loadRuntime = loadProjectionRuntime} = {}) {
  // Admit destination before opening source or building; never overwrite a failed attempt.
  output = await requireEmptyTemporaryDirectory(output);
  requireCondition(typeof targetId === 'string' && /^[1-9][0-9]{0,2}$/.test(targetId)
    && participantRef === `M${targetId}` && typeof sourceAlias === 'string' && sourceAlias.trim(),
  'local participant and source identity required');
  requireCondition(Number.isSafeInteger(tick), 'integer causal cut required');
  const budget = {bytes: 0, reservedReaderBytes: 0, deadline: Date.now()+900_000,
    outputIdentity: await fs.lstat(output)};
  const {data, bytes} = await readPinnedJSON(source, sourceHash, 64*1024**2, budget);
  requireCondition(Array.isArray(data.rounds) && data.rounds.length === 1, 'one native round required');
  const raw = data.rounds[0];
  requireCondition(Number.isSafeInteger(raw.round) && raw.round > 0
    && Number.isSafeInteger(raw.start_tick) && Number.isSafeInteger(raw.end_tick)
    && raw.start_tick <= tick && tick <= raw.end_tick, 'fresh causal cut outside round');
  requireCondition(Array.isArray(raw.frames) && raw.frames.length > 0
    && Number.isFinite(data.metadata?.tick_rate) && data.metadata.tick_rate > 0, 'native frames/rate required');
  const roster = raw.frames[0].players.map(p => ({player_id: String(p.steam_id), team: p.team, name: p.name ?? ''}));
  requireCondition(new Set(roster.map(p => p.player_id)).size === roster.length
    && roster.every(p => /^[1-9][0-9]{0,2}$/.test(p.player_id) && ['T','CT'].includes(p.team)), 'local round roster required');
  const target = roster.find(p => p.player_id === targetId);
  requireCondition(target, 'target absent from initial roster');
  const {runtime, dependencies} = await loadRuntime(output, budget);
  const options = {information: true, utilityInformation: true, soundInformation: true,
    availableKnowledge: true, completeHistory: true};
  const project = native => {
    const get = runtime.createTeamReplayProjector(runtime.normalizeRound(structuredClone(native)),
      target.team, null, data.metadata, 'calculated', options);
    requireCondition(typeof get === 'function', 'causal projection unavailable');
    return get(tick);
  };
  const projection = project(rawPrefix(raw, tick));
  assert.deepEqual(projection, project(raw), 'future invariance failed: full source differs from causal prefix');
  requireCondition(projection?.schema_id === 'stratai.team_replay_projection@14'
    && projection.history_policy === 'all_admitted_observations' && projection.round === raw.round
    && projection.tick === tick && projection.side === target.team, 'complete causal projection required');
  const deaths = (raw.events || []).filter(e => e.type === 'kill' && Number.isSafeInteger(e.tick)
    && e.tick >= raw.start_tick && e.tick <= tick).map(e => ({tick: e.tick, victim_id: String(e.victim_id)}));
  assert.deepEqual(projection.deaths.map(e => ({tick: e.tick, victim_id: String(e.victim_id)})), deaths,
    'public deaths differ from dated native feed');
  await checkDependencies(dependencies);
  const runtimeHash = sha(await fs.readFile(path.join(output, 'runtime/projection.mjs')));
  const ledger = {roster, map_reference: own(data.metadata, 'map_config') ? data.metadata.map_config : null,
    target_side: target.team, target: {local_id: targetId, participant_ref: participantRef,
      source_alias: sourceAlias, side: target.team}, public_deaths_complete: true, public_deaths: deaths};
  const projected = await writeNew(output, 'projection.json', projection, budget);
  const linked = await writeNew(output, 'ledger.json', ledger, budget);
  const receipt = {schema_id: 'stratai.player_context_compilation@1', round: raw.round, cut_tick: tick,
    round_start_tick: raw.start_tick, round_end_tick: raw.end_tick, tick_rate: data.metadata.tick_rate,
    source_sha256: sourceHash, source_bytes: bytes, source_alias: sourceAlias,
    target_local_id: targetId, participant_ref: participantRef, target_side: target.team,
    dependencies, runtime_sha256: runtimeHash, projection_sha256: projected.sha256,
    ledger_sha256: linked.sha256, future_invariance: true, public_deaths_complete: true,
    public_deaths_checked: deaths.length, exposure_status: 'prepared_not_confirmed', API_calls: 0};
  await writeNew(output, 'receipt.json', receipt, budget);
  return receipt;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const {values} = parseArgs({options: {source: {type: 'string'}, sha: {type: 'string'}, tick: {type: 'string'},
    output: {type: 'string'}, target: {type: 'string'}, 'source-alias': {type: 'string'}, 'participant-ref': {type: 'string'}}});
  try {
    const receipt = await projectPlayerContext({source: values.source, sourceHash: values.sha,
      tick: Number(values.tick), output: values.output, targetId: values.target,
      sourceAlias: values['source-alias'], participantRef: values['participant-ref']});
    process.stdout.write(JSON.stringify(receipt)+'\n');
  } catch (error) {
    process.stderr.write(`Causal context compilation failed; output retained: ${error.message}\n`);
    process.exitCode = 1;
  }
}
