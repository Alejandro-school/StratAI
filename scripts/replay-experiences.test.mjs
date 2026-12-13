import assert from 'node:assert/strict';
import {test} from 'node:test';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {packetAt, signalViewsFromRaw, buildExperiences} from './replay-experiences.mjs';

const runtime={normalizeRound:raw=>raw,createTeamReplayProjector:raw=>tick=>({
  schema_id:'stratai.team_replay_projection@11',side:'T',round:raw.round,tick,availability_tick:tick,
  place_reference_id:'test-reference',frame:{players:[],round_context:{phase:'preplant'},
    prefix_sum:raw.frames.filter(f=>f.tick<=tick).reduce((n,f)=>n+f.value,0)},
  events:raw.events.filter(e=>e.tick<=tick),
})};
const raw={round:1,frames:[0,4,8,12,16,20,24].map(tick=>({tick,value:1})),events:[{tick:24,id:'later'}]};

test('each cut is rebuilt from raw and T1 explicitly retains off-grid T0 and shared history',()=>{
  const t0=packetAt(raw,{tick_rate:4,map_name:'de_mirage'},12,runtime);
  const t1=packetAt(raw,{tick_rate:4,map_name:'de_mirage'},20,runtime,[12]);
  assert.deepEqual(t0.views.map(v=>v.tick),[0,8,12]);
  assert.deepEqual(t1.views.map(v=>v.tick),[0,8,12,16,20]);
  for(const prior of t0.views) assert.deepEqual(t1.views.find(v=>v.tick===prior.tick),prior);
  const changed={...raw,winner:'FUTURE',frames:raw.frames.map(f=>f.tick>12?{...f,value:999}:f)};
  assert.deepEqual(packetAt(changed,{tick_rate:4,map_name:'de_mirage'},12,runtime),t0);
  assert.ok(!JSON.stringify(t0).includes('later'));
  assert.equal(t0.cut_tick,12);
  assert.equal(t0.schema_id,'stratai.replay_context_input@9');
  for(const key of ['winner','seed','demo_sha256','T1','selection']) assert.equal(key in t0,false);
});

test('normalization receives no future frames or late-available events',()=>{
  const dangerous={...runtime,normalizeRound:r=>{
    const last=r.frames.at(-1).tick;
    return {...r,frames:r.frames.map(f=>({...f,value:r.frames.some(p=>p.tick>12)?999:f.value})),
      events:r.events.filter(e=>e.availability_tick===undefined || e.availability_tick<=last)};
  }};
  const r={...raw,events:[{tick:4,availability_tick:16,id:'late'}]};
  const packet=packetAt(r,{tick_rate:4,map_name:'de_mirage'},12,dangerous);
  assert.equal(packet.views.at(-1).frame.prefix_sum,4);
  assert.deepEqual(packet.views.at(-1).events,[]);
});

test('signal scanning also reconstructs each tick before normalization, including its T0 baseline',()=>{
  const dangerous={...runtime,normalizeRound:r=>({...r,
    frames:r.frames.map(f=>({...f,value:r.frames.some(p=>p.tick>f.tick)?999:f.value}))})};
  const views=signalViewsFromRaw(raw,{tick_rate:1,map_name:'de_mirage'},12,dangerous);
  for(const v of views) assert.deepEqual(v,packetAt(raw,{tick_rate:1,map_name:'de_mirage'},v.tick,dangerous).views.at(-1));
});

test('invalid output and occupied TEMP reject before even a missing source is probed',async()=>{
  const temp=await fs.mkdtemp(path.join(os.tmpdir(),'stratai-b4b-node-'));
  await fs.writeFile(path.join(temp,'retained'),'x',{flag:'wx'});
  for(const output of [temp,process.cwd(),os.tmpdir()]) {
    await assert.rejects(buildExperiences({source:'NONEXISTENT_INPUT',output}),/occupied|TEMP/);
  }
  const clean=await fs.mkdtemp(path.join(os.tmpdir(),'stratai-b4b-node-'));
  await assert.rejects(buildExperiences({source:'NONEXISTENT_INPUT',output:clean,demoHash:'0'.repeat(64),
    replayHash:'0'.repeat(64),seed:'frozen',priorJSONBytes:2**31}),/budget/);
  await assert.rejects(buildExperiences({source:'NONEXISTENT_INPUT',output:clean,demoHash:'0'.repeat(64),
    replayHash:'0'.repeat(64),seed:'frozen'}),/ENOENT/);
  assert.deepEqual(await fs.readdir(clean),[]);
});
