/** Causal selection policy for one development episode; audit fields never enter model inputs. */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';

const integer = Number.isSafeInteger;
const digest = text => createHash('sha256').update(text).digest('hex');

export function enumerateCandidates(raw, projectPrefix, rate, maximum = 4096) {
  assert.ok(integer(rate) && rate > 0, 'integer tick rate required');
  const frames = raw.frames;
  assert.ok(frames?.length && frames.every((f,i)=>integer(f.tick) && (!i || f.tick>frames[i-1].tick)), 'ordered native frames required');
  const start = frames[0].tick;
  const witness = frames.find(f => {
    const c=f.round_context;
    return c?.schema_id==='stratai.replay_round_context@2' && c.round===raw.round && c.tick===f.tick
      && c.availability_tick===f.tick && c.phase==='preplant' && integer(c.freeze_end_tick)
      && c.freeze_end_tick>=0 && c.freeze_end_tick<=f.tick;
  });
  if (!witness) return [{round:raw.round,start_tick:start,eligible:false,reason:'active_origin_unaccredited'}];
  const origin=witness.round_context.freeze_end_tick, rows=[], used=new Set();
  assert.ok(Math.floor((frames.at(-1).tick-origin)/(5*rate))+1<=maximum, 'candidate limit exceeded');
  let index=-1;
  for (let nominal=origin;nominal<=frames.at(-1).tick;nominal+=5*rate) {
    while(index+1<frames.length && frames[index+1].tick<=nominal) index++;
    const cut=index>=0?frames[index].tick:null;
    const row={round:raw.round,start_tick:start,origin_tick:origin,origin_witness_tick:witness.tick,
      nominal_tick:nominal,cut_tick:cut,offset_ticks:cut===null?null:nominal-cut,
      nominal_elapsed_seconds:(nominal-origin)/rate,elapsed_seconds:cut===null?null:(cut-origin)/rate,
      elapsed_kind:'demo_ticks_since_freeze_end_not_active_game_clock',
      stratum:cut===null?'unknown':cut-origin<30*rate?'under30':cut-origin<60*rate?'30to60':'over60'};
    let reason=null;
    if(cut===null || cut<witness.tick) reason='origin_not_yet_observed';
    else if(used.has(cut)) reason='duplicate_effective_cut';
    else {
      const v=projectPrefix(cut), c=v.frame?.round_context;
      assert.ok(v.tick===cut && v.availability_tick<=cut && v.round===raw.round && v.side==='T', 'candidate projection identity differs');
      if(c?.phase!=='preplant') reason='not_preplant';
      else if(c.freeze_end_tick!==origin || c.observation_tick!==cut || c.availability_tick>cut) reason='active_origin_contradictory';
      else if(c.eligibility?.kind!=='bomb_objective' || c.eligibility.status!=='observed') reason='objective_unaccredited';
      else if(v.frame.players.filter(p=>p.team==='T' && p.alive===true).length<2) reason='clutch_or_insufficient_own_survivors';
    }
    if(cut!==null) used.add(cut);
    rows.push({...row,eligible:reason===null,reason});
  }
  return rows;
}

export function selectCandidate(rows, seed) {
  assert.ok(typeof seed==='string' && seed.length>0 && seed.length<=256, 'explicit seed required');
  const pool=rows.filter(r=>r.eligible).map(r=>({...r,
    priority:digest(JSON.stringify([seed,r.round,r.start_tick,r.cut_tick]))}));
  pool.sort((a,b)=>a.priority.localeCompare(b.priority));
  return {selected:pool[0]||null,population:pool.length,probability:pool.length?1/pool.length:null,
    algorithm:'sha256_seed_round_start_cut_min_v1',seed};
}

const objective = v => {
  const b=v.frame?.bomb;
  if(!b || !['carried','dropped','planting','planted','defusing','resolved'].includes(b.state)
    || !integer(b.observation_tick) || !integer(b.availability_tick)
    || b.observation_tick>b.availability_tick || b.availability_tick>v.tick) return null;
  return {key:JSON.stringify([b.state,b.carrier_id??null,b.objective_phase]),tick:b.availability_tick,
    observation_tick:b.observation_tick,view_tick:v.tick};
};

export function selectT1(views, t0, rate, history=[]) {
  assert.ok(integer(t0) && integer(rate) && rate>0 && views.length && views[0].tick===t0, 'T0/rate/views required');
  assert.ok(views.every((v,i)=>integer(v.tick) && (!i || v.tick>views[i-1].tick)), 'ordered signal views required');
  const deadline=t0+10*rate, signals=[], events=new Set(), objects=new Set(), lives=new Map();
  let previousObjective=null;
  let previousPhase=views[0].frame?.round_context?.phase;
  const remember = (v, initial) => {
    for(const p of v.frame?.players||[]) {
      if(p.team!=='T'||typeof p.alive!=='boolean'||!p.source?.reference
        ||!integer(p.observation_tick)||!integer(p.availability_tick)
        ||p.observation_tick>p.availability_tick||p.availability_tick>v.tick) continue;
      const id=String(p.steam_id), before=lives.get(id);
      if(!initial&&before&&before.alive!==p.alive&&p.availability_tick>t0)
        signals.push({kind:'own_life_change',id,tick:p.observation_tick,availability_tick:p.availability_tick,
          previous_alive:before.alive,alive:p.alive,previous_observation_tick:before.observation_tick,
          basis_tick:before.view_tick});
      lives.set(id,{alive:p.alive,observation_tick:p.observation_tick,view_tick:v.tick});
    }
    for(const e of v.events||[]) {
      if(e.type!=='kill' || !e.id || !integer(e.tick) || !integer(e.availability_tick)
        || e.tick>e.availability_tick || e.availability_tick>v.tick || events.has(e.id)) continue;
      events.add(e.id);
      if(!initial && e.availability_tick>t0) signals.push({kind:'kill',tick:e.tick,availability_tick:e.availability_tick,id:e.id});
    }
    for(const o of v.utility_information?.observations||[]) {
      if(!['launch','projectile','effect'].includes(o.kind) || !o.object_id || !o.recipients?.length
        || !integer(o.observation_tick) || !integer(o.availability_tick)
        || o.observation_tick>o.availability_tick || o.availability_tick>v.tick || objects.has(o.object_id)) continue;
      objects.add(o.object_id);
      if(!initial && o.availability_tick>t0) signals.push({kind:'utility_received',tick:o.observation_tick,
        availability_tick:o.availability_tick,id:o.object_id,observation_id:o.id});
    }
  };
  assert.ok(history.every((v,i)=>v.tick<=t0&&(!i||v.tick>history[i-1].tick)), 'invalid prior history');
  for(const v of [...history,views[0]]) {
    remember(v,true);
    previousObjective=objective(v)||previousObjective;
  }
  for(const v of views.slice(1)) {
    remember(v,false);
    const current=objective(v);
    const c=v.frame?.round_context;
    const plantedTransition=previousPhase==='preplant'&&c?.phase==='planted'
      &&integer(c.observation_tick)&&integer(c.availability_tick)
      &&c.observation_tick<=c.availability_tick&&c.availability_tick<=v.tick&&c.availability_tick>t0;
    if(current && previousObjective && current.key!==previousObjective.key && current.tick>t0)
      signals.push({kind:'objective_change',tick:v.frame.bomb.observation_tick,availability_tick:current.tick,
        basis_tick:previousObjective.view_tick,basis_observation_tick:previousObjective.observation_tick,
        basis_availability_tick:previousObjective.tick});
    else if(plantedTransition) signals.push({kind:'objective_change',tick:c.observation_tick,
      availability_tick:c.availability_tick,basis:'round_phase_transition'});
    if(current) previousObjective=current;
    if(['preplant','planted','ended'].includes(c?.phase)) previousPhase=c.phase;
    if(c?.phase==='ended' && integer(c.end_tick) && c.end_tick>t0 && c.end_tick<=v.tick)
      signals.push({kind:'round_end',tick:c.end_tick,availability_tick:c.end_tick,witness_tick:v.tick});
  }
  const boundary=Math.min(deadline,...signals.map(s=>s.availability_tick));
  const tied=signals.filter(s=>s.availability_tick===boundary);
  const reasons=[...new Set([...tied.map(s=>s.kind),...(boundary===deadline?['deadline']:[])])].sort();
  const effective=views.filter(v=>v.tick<=boundary).at(-1);
  const terminal=tied.some(s=>s.kind==='round_end');
  const second=effective.tick>t0;
  return {nominal_deadline_tick:deadline,boundary_tick:boundary,cut_tick:effective.tick,
    offset_ticks:boundary-effective.tick,reasons,signals:tied,terminal_only:terminal,
    signal_observable_at_cut:tied.length>0 && tied.every(s=>(s.witness_tick??s.availability_tick)<=effective.tick),
    pair_evaluable:second&&!terminal,censored:!second||terminal||effective.tick<boundary,
    reason:terminal?'terminal_frontier_only':!second?'no_later_admissible_sample':effective.tick<boundary?'discrete_boundary_gap':null};
}
