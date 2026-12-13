/** Offline T0/T1 development preparation. No model, tactical labels or promotion. */
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {parseArgs} from 'node:util';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {requireEmptyTemporaryDirectory, readPinnedJSON, loadProjectionRuntime,
  projectRound, rawPrefix, nativeSampleTicks, writeNew} from './replay-development.mjs';
import {enumerateCandidates, selectCandidate, selectT1} from './replay-experience-selection.mjs';

const MIB=1024**2;
const sha=data=>createHash('sha256').update(data).digest('hex');

export function packetAt(raw, metadata, cut, runtime, retainedTicks=[]) {
  const prefix=rawPrefix(raw,cut);
  assert.equal(prefix.frames.at(-1)?.tick,cut,'cut must be a native sample');
  const {project}=projectRound(prefix,metadata,runtime);
  const native=new Set(prefix.frames.map(f=>f.tick));
  assert.ok(retainedTicks.every(t=>t<=cut&&native.has(t)), 'retained cut not in native prefix');
  const ticks=[...new Set([...nativeSampleTicks(prefix.frames,metadata.tick_rate*2),...retainedTicks])].sort((a,b)=>a-b);
  assert.ok(ticks.length<=4096,'view limit exceeded');
  const views=ticks.map(project);
  return {schema_id:'stratai.replay_context_input@9',map_name:'de_mirage',place_reference_id:views[0].place_reference_id,
    side:'T',tick_rate:metadata.tick_rate,start_tick:prefix.frames[0].tick,cut_tick:cut,views};
}

function assertPrefixInvariant(raw, metadata, packet, runtime, retainedTicks) {
  const cut=packet.cut_tick;
  const mutated={...raw,winner:'UNTRUSTED_FUTURE',score:{T:999,CT:999},end_tick:cut+100000,
    frames:raw.frames.map(f=>({...f,players:(f.players||[]).map(p=>f.tick>cut||p.team==='CT'
      ?{...p,x:-999999,health:0,money:999999,armor:999}:p)})),
    events:(raw.events||[]).map(e=>e.tick>cut?{...e,id:'UNTRUSTED_FUTURE'}:e)};
  assert.deepEqual(packetAt(mutated,metadata,cut,runtime,retainedTicks),packet,'future/oracle changed causal input');
}

export function signalViewsFromRaw(raw, metadata, t0, runtime, timely=()=>{}) {
  const native=raw.frames.filter(f=>f.tick>t0),deadline=t0+10*metadata.tick_rate;
  const horizon=native.find(f=>f.tick>deadline)?.tick??native.at(-1)?.tick??t0;
  return [t0,...native.filter(f=>f.tick<=horizon).map(f=>f.tick)].map(tick=>{
    timely();
    return projectRound(rawPrefix(raw,tick),metadata,runtime).project(tick);
  });
}

export async function buildExperiences({source,output,replayHash,demoHash,seed,priorJSONBytes=0}) {
  output=await requireEmptyTemporaryDirectory(output);
  assert.ok(/^[a-f0-9]{64}$/.test(demoHash),'demo SHA-256 required');
  assert.ok(Number.isSafeInteger(priorJSONBytes)&&priorJSONBytes>=0&&priorJSONBytes<2048*MIB,'invalid carried JSON budget');
  selectCandidate([],seed); // Validate selection configuration before source reads.
  const started=Date.now(),budget={bytes:priorJSONBytes,reservedReaderBytes:0,
    deadline:started+1800_000,outputIdentity:await fs.lstat(output)};
  const timely=()=>assert.ok(Date.now()<=budget.deadline,'cooperative deadline exceeded');
  try {
    const {data:replay,bytes}=await readPinnedJSON(source,replayHash,512*MIB,budget);
    assert.ok(replay.metadata?.match_id==='demo-'+demoHash.slice(0,20)
      &&replay.metadata.map_name==='de_mirage','aliased development source differs');
    const rate=replay.metadata.tick_rate;
    assert.ok(Number.isSafeInteger(rate)&&rate>0&&replay.rounds?.length>0&&replay.rounds.length<=64,'round/rate limit exceeded');
    const frameCount=replay.rounds.reduce((n,r)=>n+(r.frames?.length||0),0);
    assert.ok(frameCount>0&&frameCount<=200000,'native frame limit exceeded');
    const {runtime,dependencies}=await loadProjectionRuntime(output,budget);
    // Only map/rate are required by this calculated projection. Match identity
    // remains in custody and never becomes a model feature.
    const metadata={map_name:'de_mirage',tick_rate:rate};
    const candidates=[],identities=new Set();
    for(const raw of replay.rounds) {
      timely();
      const identity=JSON.stringify([raw.round,raw.frames?.[0]?.tick]);
      assert.ok(Number.isInteger(raw.round)&&!identities.has(identity),'duplicate/invalid round instance');
      identities.add(identity);
      const rows=enumerateCandidates(raw,cut=>{timely();return projectRound(rawPrefix(raw,cut),metadata,runtime).project(cut);},rate);
      candidates.push(...rows);
      assert.ok(candidates.length<=4096,'total candidate limit exceeded');
    }
    const selection=selectCandidate(candidates,seed);
    let experience=null;
    if(selection.selected) {
      const selected=selection.selected;
      const raw=replay.rounds.find(r=>r.round===selected.round&&r.frames[0].tick===selected.start_tick);
      const t0=packetAt(raw,metadata,selected.cut_tick,runtime);
      timely();
      const signalViews=signalViewsFromRaw(raw,metadata,selected.cut_tick,runtime,timely);
      assert.deepEqual(signalViews[0],t0.views.at(-1),'signal baseline differs from T0');
      const frontier=selectT1(signalViews,selected.cut_tick,rate,t0.views);
      const retained=[selected.cut_tick,...frontier.signals.map(s=>s.basis_tick)
        .filter(t=>Number.isInteger(t)&&t>selected.cut_tick&&t<=frontier.cut_tick)];
      // A terminal outcome is audit metadata only, never a second model reading.
      const t1=frontier.pair_evaluable?packetAt(raw,metadata,frontier.cut_tick,runtime,retained):null;
      if(t1) for(const v of t0.views) assert.deepEqual(t1.views.find(next=>next.tick===v.tick),v,'shared causal history changed');
      assertPrefixInvariant(raw,metadata,t0,runtime,[]);
      if(t1) assertPrefixInvariant(raw,metadata,t1,runtime,retained);
      timely();
      const a0=await writeNew(output,'E001-T0.json',t0,budget);
      const a1=t1?await writeNew(output,'E001-T1.json',t1,budget):null;
      experience={id:'E001',round:selected.round,round_start_tick:selected.start_tick,T0:selected,T1:frontier,
        history:{first_native_tick:raw.frames[0].tick,active_origin_tick:selected.origin_tick,
          first_native_minus_origin_ticks:raw.frames[0].tick-selected.origin_tick,sampling_seconds:2,
          shared_T0_cut_retained_in_T1:Boolean(t1)},
        packets:{T0:a0,T1:a1},views:{T0:t0.views.length,T1:t1?.views.length??0},
        probes:{future_oracle_invariant:true,independent_raw_prefixes:true,shared_history_invariant:Boolean(t1)}};
    }
    const receipt={format:'stratai.replay_development_experiences@1',development_only:true,
      demo_sha256:demoHash,source:{bytes,sha256:replayHash},input_contract:'stratai.replay_context_input@9',
      projection_contract:'stratai.team_replay_projection@11',prior_JSON_bytes:priorJSONBytes,
      selection,candidates,experience,rounds_examined:replay.rounds.length,native_frames:frameCount,
      dependencies,runtime_sha256:sha(await fs.readFile(path.join(output,'runtime/projection.mjs'))),
      elapsed_seconds:(Date.now()-started)/1000,JSON_bytes_before_manifest:budget.bytes,
      reserved_packet_read_bytes:budget.reservedReaderBytes,training_allowed:false,product_supported:false,independent_evaluation:false,
      limits:['One exposed development match, excluded from the30 new matches; no split.',
        'Discrete history, unknown build/patch applicability and actual perception/communication.',
        'No contact-episode trigger; utility deduplicated by object, life changes require dated events or known own state.',
        'Selection/frontier/custody metadata must not be delivered as T0/T1 model features.',
        'No model, inference, retrieval, learning, labels or promotion.']};
    assert.ok(Buffer.byteLength(JSON.stringify(receipt)+'\n')<=2*MIB,'metadata manifest limit exceeded');
    const manifest=await writeNew(output,'experiences.json',receipt,budget);
    return {ok:true,manifest,selected:experience?.id??null,pair_evaluable:experience?.T1.pair_evaluable??false,
      candidates:candidates.length,eligible:selection.population,JSON_bytes_read_and_written:budget.bytes,
      reserved_subsequent_read_bytes:budget.reservedReaderBytes,elapsed_seconds:receipt.elapsed_seconds};
  } catch(error) {
    error.audit={JSON_bytes_read_and_written:budget.bytes,elapsed_seconds:(Date.now()-started)/1000};
    throw error;
  }
}

if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
  const {values}=parseArgs({options:{source:{type:'string'},output:{type:'string'},'replay-sha256':{type:'string'},
    'demo-sha256':{type:'string'},seed:{type:'string'},'prior-json-bytes':{type:'string',default:'0'}}});
  try {console.log(JSON.stringify(await buildExperiences({source:values.source,output:values.output,
    replayHash:values['replay-sha256'],demoHash:values['demo-sha256'],seed:values.seed,priorJSONBytes:Number(values['prior-json-bytes'])})));}
  catch(error) {console.error(JSON.stringify({ok:false,error_type:error.code||error.name,...error.audit}));process.exitCode=1;}
}
