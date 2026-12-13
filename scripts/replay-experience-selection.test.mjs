import assert from 'node:assert/strict';
import {test} from 'node:test';
import {enumerateCandidates, selectCandidate, selectT1} from './replay-experience-selection.mjs';

const view = (tick, extra = {}) => ({tick, availability_tick: tick, round: 1, side: 'T',
  frame: {round_context: {phase: 'preplant', freeze_end_tick: 0,
    observation_tick: tick, availability_tick: tick,
    eligibility: {kind: 'bomb_objective', status: 'observed'}},
  players: [1,2].map(steam_id => ({steam_id: String(steam_id), team: 'T', alive: true})),
  bomb: {state: 'carried', carrier_id: '1', objective_phase: 'preplant', observation_tick: tick, availability_tick: tick}},
  events: [], utility_information: {observations: []}, ...extra});
const rawRound = ticks => ({round: 1, frames: ticks.map(tick => ({tick, round_context: {
  schema_id: 'stratai.replay_round_context@2', round: 1, tick, availability_tick: tick, freeze_end_tick: 0, phase: 'preplant'}}))});
const utility = (id, object_id, tick, kind='projectile') => ({id, object_id, kind,
  observation_tick: tick, availability_tick: tick, recipients: [{player_id: '1'}]});

test('grid uses observed origin, never a later sample; records offset, exclusions and deduplication', () => {
  const raw = rawRound([0, 4, 14, 16, 20]);
  const rows = enumerateCandidates(raw, tick => view(tick), 1);
  assert.deepEqual(rows.map(r => [r.nominal_tick, r.cut_tick, r.offset_ticks]), [[0,0,0],[5,4,1],[10,4,6],[15,14,1],[20,20,0]]);
  assert.equal(rows[2].reason, 'duplicate_effective_cut');
  assert.equal(rows.filter(r => r.eligible).length, 4);
  const clutch = enumerateCandidates(rawRound([0,5,10]), tick => {const v=view(tick); v.frame.players.pop(); return v;}, 1);
  assert.ok(clutch.every(r => !r.eligible && r.reason === 'clutch_or_insufficient_own_survivors'));
  raw.frames.forEach(f => f.round_context.freeze_end_tick = 100);
  assert.equal(enumerateCandidates(raw, tick => view(tick), 1)[0].reason, 'active_origin_unaccredited');
});

test('seeded selection is stable across input order and ignores outcomes or T1 quality', () => {
  const rows = [0,5,10].map(cut_tick => ({round: 1, start_tick: 0, cut_tick, eligible: true, future_winner: 'T'}));
  const a = selectCandidate(rows, 'fixed-before-data');
  const b = selectCandidate([...rows].reverse().map(r => ({...r, future_winner:'CT', future_signal:999})), 'fixed-before-data');
  assert.equal(a.selected.cut_tick, b.selected.cut_tick);
  assert.equal(a.population, 3);
  assert.equal(a.probability, 1/3);
  assert.equal(selectCandidate([], 'fixed').selected, null);
});

test('organizational elapsed stratum describes the effective sample, retaining nominal elapsed separately',()=>{
  const rows=enumerateCandidates(rawRound([0,29,31]),tick=>view(tick),1);
  const at30=rows.find(r=>r.nominal_tick===30);
  assert.equal(at30.cut_tick,29);
  assert.equal(at30.nominal_elapsed_seconds,30);
  assert.equal(at30.elapsed_seconds,29);
  assert.equal(at30.stratum,'under30');
});

test('future origin, wrong phase, missing objective and unknown alive do not admit T0', () => {
  const raw = rawRound([0]);
  for (const mutate of [v=>v.frame.round_context.phase='planted',
    v=>v.frame.round_context.eligibility.status='unknown',
    v=>v.frame.players.forEach(p=>p.alive=null)]) {
    const rows=enumerateCandidates(raw, tick=>{const v=view(tick); mutate(v); return v;},1);
    assert.equal(rows[0].eligible, false);
  }
  assert.throws(()=>enumerateCandidates(raw,tick=>view(tick),0));
  assert.throws(()=>enumerateCandidates(rawRound([0,20]),tick=>view(tick),1,2));
});

test('T1 ignores contact sample IDs, grenade refreshes, positions and sound; deadline cannot be displaced', () => {
  const start=view(0); start.utility_information.observations=[utility('u0','projectile:1',0)];
  const later=view(4); later.utility_information.observations=[utility('u4','projectile:1',4)];
  later.information={contacts:[{id:'new-per-frame',observation_tick:4}]};
  later.sound_information={observations:[{id:'sound',availability_tick:4}]};
  const after=view(12); after.events=[{id:'late',type:'kill',tick:12,availability_tick:12}];
  const result=selectT1([start,later,view(8),after],0,1);
  assert.equal(result.boundary_tick,10);
  assert.equal(result.cut_tick,8);
  assert.deepEqual(result.reasons,['deadline']);
  assert.equal(result.pair_evaluable,true);
});

test('T1 uses availability, deduplicates utility object identity, retains tied signals and visibility', () => {
  const first=view(0), next=view(4), last=view(8);
  next.events=[{id:'k',type:'kill',tick:2,availability_tick:4}];
  next.utility_information.observations=[utility('u','projectile:2',4,'launch')];
  last.utility_information.observations=[utility('refresh','projectile:2',8)];
  const result=selectT1([first,next,last],0,1);
  assert.equal(result.boundary_tick,4);
  assert.equal(result.cut_tick,4);
  assert.deepEqual(result.reasons,['kill','utility_received']);
  assert.equal(result.signal_observable_at_cut,true);
  const gap=selectT1([first,{...next,tick:6,availability_tick:6}],0,1);
  assert.equal(gap.boundary_tick,4);
  assert.equal(gap.cut_tick,0);
  assert.equal(gap.pair_evaluable,false);
  assert.equal(gap.signal_observable_at_cut,false);
});

test('objective possession changes trigger; coordinates and unknown states cannot invent a change', () => {
  const first=view(0), moved=view(4), changed=view(8);
  moved.frame.bomb.x=100;
  changed.frame.bomb.carrier_id='2';
  const result=selectT1([first,moved,changed],0,1);
  assert.equal(result.boundary_tick,8);
  assert.deepEqual(result.reasons,['objective_change']);
  moved.frame.bomb.state='unknown';
  assert.deepEqual(selectT1([first,moved,view(8)],0,1).reasons,['deadline']);
});

test('an accredited planting transition is an objective signal before the deadline',()=>{
  const first=view(0), planting=view(4);
  planting.frame.bomb.state='planting';
  const result=selectT1([first,planting,view(8)],0,1);
  assert.equal(result.boundary_tick,4);
  assert.deepEqual(result.reasons,['objective_change']);
});

test('known round phase transition to planted triggers even when prior C4 possession was unknown',()=>{
  const first=view(0), planted=view(4);
  first.frame.bomb.state='unknown';
  planted.frame.bomb.state='planted';
  planted.frame.bomb.objective_phase='planted';
  planted.frame.round_context.phase='planted';
  const result=selectT1([first,planted,view(8)],0,1);
  assert.equal(result.boundary_tick,4);
  assert.deepEqual(result.reasons,['objective_change']);
  planted.frame.bomb.state='unknown';
  assert.equal(selectT1([first,planted,view(8)],0,1).boundary_tick,4);
});

test('dated life changes of an existing teammate trigger; disappearance and unknown life do not',()=>{
  const own=(alive,tick)=>({steam_id:'1',team:'T',alive,observation_tick:tick,availability_tick:tick,
    source:{kind:'demo_replay_frame',reference:`frame:${tick}:player:1`}});
  const first=view(0), dead=view(4), absent=view(4), unknown=view(4);
  first.frame.players=[own(true,0)]; dead.frame.players=[own(false,4)];
  absent.frame.players=[]; unknown.frame.players=[own(null,4)];
  const result=selectT1([first,dead,view(8)],0,1);
  assert.equal(result.boundary_tick,4);
  assert.deepEqual(result.reasons,['own_life_change']);
  for(const gap of [absent,unknown]) assert.deepEqual(selectT1([first,gap,view(8)],0,1).reasons,['deadline']);
});

test('signals retain an acquired prior witness and can reuse dated known history before an unknown T0',()=>{
  const unknown=view(0), carried=view(4), planting=view(8);
  unknown.frame.bomb.state='unknown'; planting.frame.bomb.state='planting';
  const acquired=selectT1([unknown,carried,planting],0,1);
  assert.equal(acquired.signals[0].basis_tick,4);
  const t0=view(4); t0.frame.bomb.state='unknown';
  const historical=selectT1([t0,planting],4,1,[view(0),t0]);
  assert.equal(historical.boundary_tick,8);
  assert.equal(historical.signals[0].basis_tick,0);
});

test('terminal frontier stays outside the second model reading and no-later-cut remains censored', () => {
  const end=view(8); end.frame.round_context.phase='ended'; end.frame.round_context.end_tick=7;
  const result=selectT1([view(0),view(4),end],0,1);
  assert.equal(result.boundary_tick,7);
  assert.equal(result.cut_tick,4);
  assert.equal(result.terminal_only,true);
  assert.equal(result.pair_evaluable,false);
  assert.deepEqual(result.reasons,['round_end']);
  const missing=selectT1([view(0)],0,1);
  assert.equal(missing.cut_tick,0);
  assert.equal(missing.censored,true);
  assert.equal(missing.pair_evaluable,false);
});
