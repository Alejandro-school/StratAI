import assert from 'node:assert/strict';
import {test} from 'node:test';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {projectPlayerContext} from './replay-player-context.mjs';

const sha = raw => createHash('sha256').update(raw).digest('hex');
const compiler = fileURLToPath(new URL('./replay-player-context.mjs', import.meta.url));
const sourceData = () => ({metadata: {tick_rate: 64, map_name: 'de_mirage', map_config: {}}, rounds: [{
  round: 8, start_tick: 100, end_tick: 110, frames: [100, 104].map(tick => ({tick, players: [
    {steam_id: '1', name: 'P01', team: 'T', alive: true}, {steam_id: '9', name: 'P09', team: 'CT', alive: true}]})),
  events: [{type: 'kill', tick: 104, victim_id: '1', victim_team: 'T'}],
}]});

async function setup(data = sourceData()) {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'stratai-context-compiler-node-'));
  const source = path.join(root, 'source.json'), output = path.join(root, 'projection');
  const bytes = JSON.stringify(data);
  await fs.mkdir(output); await fs.writeFile(source, bytes, {flag: 'wx'});
  return {source, output, sourceHash: sha(bytes), tick: 102, targetId: '9', sourceAlias: 'synthetic', participantRef: 'M9'};
}

function loader(transform = value => value) {
  return async output => {
    await fs.mkdir(path.join(output, 'runtime'));
    await fs.writeFile(path.join(output, 'runtime/projection.mjs'), 'export default null;\n', {flag: 'wx'});
    return {dependencies: {'scripts/replay-player-context.mjs': sha(await fs.readFile(compiler))}, runtime: {
      normalizeRound: value => value,
      createTeamReplayProjector: (raw, side, unused, metadata, policy, options) => tick => {
        assert.equal(policy, 'calculated'); assert.equal(options.completeHistory, true);
        assert.equal(options.availableKnowledge, true);
        const frames = raw.frames.filter(f => f.tick <= tick).map(f => ({...f, players: f.players.filter(p => p.team === side)}));
        return transform({schema_id: 'stratai.team_replay_projection@14', history_policy: 'all_admitted_observations',
          round: raw.round, side, tick, availability_tick: frames.at(-1).tick, frame: frames.at(-1), frames,
          events: [], deaths: raw.events.filter(e => e.type === 'kill' && e.tick <= tick)}, raw);
      },
    }};
  };
}

test('exports a generic causal compiler with full provenance and prepared semantics for both sides', async () => {
  for (const [targetId, participantRef, side] of [['9', 'M9', 'CT'], ['1', 'M1', 'T']]) {
    const args = {...await setup(), targetId, participantRef};
    const receipt = await projectPlayerContext(args, {loadRuntime: loader()});
    const projectionRaw = await fs.readFile(path.join(args.output, 'projection.json'));
    const ledgerRaw = await fs.readFile(path.join(args.output, 'ledger.json'));
    assert.equal(receipt.projection_sha256, sha(projectionRaw));
    assert.equal(receipt.ledger_sha256, sha(ledgerRaw));
    assert.equal(receipt.runtime_sha256, sha(await fs.readFile(path.join(args.output, 'runtime/projection.mjs'))));
    assert.equal(receipt.future_invariance, true);
    assert.equal(receipt.round_start_tick, 100);
    assert.equal(receipt.round_end_tick, 110);
    assert.equal(receipt.tick_rate, 64);
    assert.equal(receipt.exposure_status, 'prepared_not_confirmed');
    assert.equal(receipt.API_calls, 0);
    assert.equal(JSON.parse(projectionRaw).side, side);
    assert.deepEqual(JSON.parse(ledgerRaw).target, {local_id: targetId, participant_ref: participantRef,
      source_alias: 'synthetic', side});
  }
});

test('verifies deaths and can prepare a discovery cut after the target dies', async () => {
  const args = {...await setup(), tick: 105, targetId: '1', participantRef: 'M1'};
  const receipt = await projectPlayerContext(args, {loadRuntime: loader()});
  assert.equal(receipt.public_deaths_checked, 1);
  assert.equal(receipt.public_deaths_complete, true);
});

test('rejects occupied/non-TEMP output before reading input, with no overwrites', async () => {
  const args = await setup();
  await fs.writeFile(path.join(args.output, 'keep'), 'unchanged', {flag: 'wx'});
  await assert.rejects(projectPlayerContext({...args, source: 'MISSING'}, {loadRuntime: loader()}), /occupied/);
  assert.equal(await fs.readFile(path.join(args.output, 'keep'), 'utf8'), 'unchanged');
  await assert.rejects(projectPlayerContext({...args, output: process.cwd()}, {loadRuntime: loader()}), /TEMP/);
});

test('source pins and participant binding fail before building', async () => {
  const never = async () => assert.fail('runtime must not build');
  for (const mutation of [{sourceHash: '0'.repeat(64)}, {participantRef: 'M1'}, {targetId: '3', participantRef: 'M3'}, {tick: 99}]) {
    const args = {...await setup(), ...mutation};
    await assert.rejects(projectPlayerContext(args, {loadRuntime: never}));
  }
});

test('future-sensitive projection or incomplete death feed cannot be certified', async () => {
  await assert.rejects(projectPlayerContext(await setup(), {loadRuntime: loader((value, raw) => ({...value, leak: raw.end_tick}))}), /causal|future|equal/i);
  const args = {...await setup(), tick: 105};
  await assert.rejects(projectPlayerContext(args, {loadRuntime: loader(value => ({...value, deaths: []}))}), /deaths|equal/i);
});

test('wrong projection schema and changed dependency pins are rejected', async () => {
  await assert.rejects(projectPlayerContext(await setup(), {loadRuntime: loader(value => ({...value, schema_id: 'legacy'}))}), /projection/);
  const changed = async (...args) => {
    const result = await loader()(...args); result.dependencies['scripts/replay-player-context.mjs'] = '0'.repeat(64); return result;
  };
  await assert.rejects(projectPlayerContext(await setup(), {loadRuntime: changed}), /dependency/);
});

function projectionData() {
  const data = sourceData();
  const raw = data.rounds[0];
  raw.event_context = {schema_id: 'stratai.replay_events@1', events: []};
  for (const frame of raw.frames) {
    for (const player of frame.players) Object.assign(player, {x: 0, y: 0, z: 0, health: 100});
    frame.round_context = {schema_id: 'stratai.replay_round_context@2', round: 8,
      tick: frame.tick, availability_tick: frame.tick, phase: 'preplant', freeze_end_tick: 100,
      elapsed_seconds: (frame.tick-100)/64, end_tick: null, winner: '', configured_duration_seconds: 115,
      pause_state: 'unknown', clock_status: 'unavailable', round_remaining_seconds: null, bomb_remaining_seconds: null};
  }
  return data;
}

test('the real bundled projector compiles a synthetic cut and the historical diagnostic stays at @11', async () => {
  const data = projectionData();
  const raw = data.rounds[0];
  const args = await setup(data);
  const receipt = await projectPlayerContext(args);
  const projection = JSON.parse(await fs.readFile(path.join(args.output, 'projection.json'), 'utf8'));
  assert.equal(projection.schema_id, 'stratai.team_replay_projection@14');
  assert.equal(projection.frame.players.find(p => p.steam_id === '9').team, 'CT');
  assert.equal(projection.events.some(e => e.tick > args.tick), false);
  assert(receipt.dependencies['frontend/src/features/replay2d/domain/replayEvents.js']);
  const {pathToFileURL} = await import('node:url');
  const runtime = await import(pathToFileURL(path.join(args.output, 'runtime/projection.mjs')));
  const {projectRound} = await import('./replay-development.mjs');
  assert.equal(projectRound(raw, data.metadata, runtime).project(102).schema_id, 'stratai.team_replay_projection@11');
});

async function projectAt(data, tick) {
  const args = await setup(data);
  await projectPlayerContext({...args, tick});
  return JSON.parse(await fs.readFile(path.join(args.output, 'projection.json'), 'utf8'));
}

test('the real @14 cut isolates hidden state and dates the observer’s visual evidence', async t => {
  const data = projectionData();
  const raw = data.rounds[0];
  raw.events = [];
  const position = {x: 240, y: 120, z: 0};
  for (const frame of raw.frames) Object.assign(frame.players.find(p => p.steam_id === '1'), position);
  raw.calculated_vision = {schema_id: 'stratai.calculated_vision@2',
    producer: 'go.reaction.world_occlusion_v2', sample_stride_ticks: 4,
    samples: raw.frames.map(({tick}) => ({tick, availability_tick: tick, status: 'calculated', contacts: []}))};

  const before = await projectAt(data, 102);
  assert.equal(before.schema_id, 'stratai.team_replay_projection@14');
  assert.deepEqual(before.frame.players.map(p => p.steam_id), ['9']);
  assert.deepEqual(before.information.observations, []);
  const seen = structuredClone(data);
  seen.rounds[0].calculated_vision.samples[1].contacts.push({
    observer_id: '9', observer_side: 'CT', subject_id: '1', subject_side: 'T', ...position});

  await t.test('a future contact cannot change an earlier cut', async () => {
    assert.deepEqual(await projectAt(seen, 102), before);
  });

  await t.test('moving an unobserved opponent in the current frame cannot change the cut', async () => {
    const hidden = structuredClone(data);
    hidden.rounds[0].frames[0].players.find(p => p.steam_id === '1').x = 9123;
    assert.deepEqual(await projectAt(hidden, 102), before);
  });

  await t.test('only the admitted visual signal supplies a dated estimate to its observer', async () => {
    assert.deepEqual((await projectAt(data, 104)).information.observations, []);
    const cut = await projectAt(seen, 104);
    const observations = cut.information.observations;
    assert.equal(observations.length, 1);
    const [row] = observations;
    assert.equal(row.observer_id, '9');
    assert.equal(row.subject_id, '1');
    assert.equal(row.source.kind, 'go_calculated_contact');
    assert.equal(row.status, 'estimated');
    assert.equal(row.observation_tick, 104);
    assert.equal(row.availability_tick, 104);
    assert.deepEqual(row.position, position);
    assert.deepEqual(row.recipients, [{player_id: '9', kind: 'individual_observation', reception: 'origin',
      availability_tick: 104}]);
  });
});
