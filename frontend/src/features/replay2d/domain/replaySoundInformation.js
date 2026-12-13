import catalog from '../../../../../backend/go-service/pkg/sound/cs2_profiles.json';
import actorPolicy from '../../../../../ai_coach/contracts/replay_actor_sound_policy.json';
import {resolveReplayPlace} from './replayPlaces';

export const SOUND_INFORMATION_SCHEMA = 'stratai.replay_sound_information@1';
export const SOUND_TEAM_REPLAY_SCHEMA = 'stratai.team_replay_projection@11';
export const AVAILABLE_SOUND_TEAM_REPLAY_SCHEMA = 'stratai.team_replay_projection@12';
export const AVAILABLE_KNOWLEDGE_TEAM_REPLAY_SCHEMA = 'stratai.team_replay_projection@13';
export const SOUND_LOCALIZATION_MODEL = 'native_player_at_admitted_actor_sound@1';
export const SOUND_POSITION_MODEL = 'native_sound_origin_under_calculated_reception';
export const SOUND_CATALOG_SHA256 = 'be731fec74d709e3c2975a944b61a5d2858436071165e2be107bf2772076e689';
const profiles = new Map(catalog.events.map(p=>[p.event.toLowerCase(),p]));
const sources = ['net.CMsgSosStartSoundEvent','net.CCSUsrMsg_WeaponSound','net.CMsgTEFireBullets'];
const order = (a,b)=>a.localeCompare(b,'en',{numeric:true});
const point = p=>p && [p.X,p.Y,p.Z].every(Number.isFinite);
const at = (frames,tick)=>{let low=0,high=frames.length;while(low<high){const mid=(low+high)>>1;if(frames[mid].tick<=tick)low=mid+1;else high=mid;}return frames[low-1];};
// Native material/weapon profile variants are range evidence, not distinct
// perceived people or types. Retain the latest dated category per region.
const cell = o=>JSON.stringify([o.kind,o.source_side,o.region.candidates.map(c=>c.id),
  ...(o.emitter_location?.status==='located'?[o.emitter_location.contact_id]:[])]);
const recent = rows=>{const map=new Map();for(const o of rows)map.set(cell(o),o);return [...map.values()].map(o=>o.id).sort(order);};

function actorAttached(e,p) {
  return actorPolicy.catalog_sha256===SOUND_CATALOG_SHA256
    && actorPolicy.position_sources[e.source]?.includes(e.position_source)
    && !actorPolicy.excluded_events.includes(p.event)
    && (actorPolicy.actor_families.includes(p.family)||actorPolicy.actor_events.includes(p.event));
}

// The native actor binding is internal. Number contacts only after audibility
// admission in chronological order; future/inaudible actors cannot affect IDs.
function locateActors(rows,round) {
  const emissions=new Map((round?.sound_information?.emissions||[]).map(e=>[e.id,e])),actors=new Map();
  for(const row of rows) {
    const e=emissions.get(row.source.emission_reference),p=profiles.get(e.profile.toLowerCase());
    let location={status:'unavailable',reason:'not_actor_attached_source'};
    if(actorAttached(e,p)) {
      location={status:'unavailable',reason:'native_actor_unavailable'};
      const id=String(e.emitter_id||'0'),actor=e.native_observers.filter(o=>String(o.player_id)===id);
      if(id!=='0'&&['T','CT'].includes(e.emitter_side)&&actor.length===1
        &&actor[0].side===e.emitter_side&&point(actor[0].native_position)) {
        if(!actors.has(id))actors.set(id,`audible-contact:${actors.size+1}`);
        const a=actor[0].native_position;
        location={status:'located',contact_id:actors.get(id),position:{x:a.X,y:a.Y,z:a.Z},
          basis:'native_player_at_admitted_sound_tick',emission_position_source:e.position_source};
      }
    }
    row.emitter_location=location;
  }
}

// Legacy output keeps regions only. The explicit available-position policy also
// delivers the dated sound origin, without recognized identity or actor tracking.
function soundRows(round,side,mapName,{availablePositions=false,availableKnowledge=false,completeHistory=false}={}) {
  if(!round||!['T','CT'].includes(side))return {rows:[],frames:[],start:0,valid:false};
  const start=round.start_tick,frames=[...(round.frames||[])].filter(f=>f.tick>=start).sort((a,b)=>a.tick-b.tick);
  const deaths=(round.events||[]).filter(e=>e.type==='kill'&&e.tick>=start);
  const source=round.sound_information;
  const valid=source?.schema_id==='stratai.calculated_sound_information@1'
    && source.producer==='go.replay.native_sound_profile_3d_v1' && source.catalog_id===catalog.catalog_id
    && source.catalog_sha256===SOUND_CATALOG_SHA256;
  const emissions=new Map(),duplicate=new Set();
  for(const e of valid?source.emissions||[]:[]) {
    if(emissions.has(e.id))duplicate.add(e.id);
    emissions.set(e.id,e);
  }
  const rows=[],ids=new Set();
  for(const o of valid?source.observations||[]:[]) {
    const e=emissions.get(o.emission_id),p=profiles.get(e?.profile?.toLowerCase());
    const when=o.tick,who=String(o.observer_id),basis=at(frames,when);
    const own=(basis?.players||[]).filter(p=>p.team===side),observer=e?.native_observers?.filter(p=>String(p.player_id)===who);
    if(!e||duplicate.has(e.id)||!p?.usable||p.local_only||p.silent||!p.broadcast||!sources.includes(e.source)
      ||e.family!==p.family||e.radius_units!==p.radius_units||e.radius_basis!==p.radius_basis
      ||!point(e.native_position)||!Number.isInteger(when)||when<start||e.tick!==when||e.availability_tick!==when
      ||o.availability_tick!==when||o.observer_side!==side||o.status!=='estimated_possible_reception'
      ||!['T','CT','unknown'].includes(e.emitter_side)||e.emitter_side===side||String(e.emitter_id)===who
      ||typeof o.id!=='string'||!/^sound-observation:\d+$/.test(o.id)||ids.has(o.id)
      ||!/^sound-emission:\d+$/.test(e.id)||observer?.length!==1||!observer[0].alive||observer[0].side!==side
      ||!point(observer[0].native_position)||!own.some(p=>String(p.steam_id)===who&&p.alive)
      ||deaths.some(d=>String(d.victim_id)===who&&d.tick<=when))continue;
    if(e.source==='net.CMsgSosStartSoundEvent'&&e.native_sound_hash!==p.hash)continue;
    if(availableKnowledge&&actorPolicy.source_families[e.source]&&!actorPolicy.source_families[e.source].includes(p.family))continue;
    if(e.source==='net.CMsgTEFireBullets'&&catalog.fire_sounds_by_item_definition[String(e.native_item_definition)]?.[String(e.native_sound_type)]!==p.event)continue;
    const volume=e.native_volume??p.volume;
    if(!Number.isFinite(volume)||volume<=0)continue;
    const a=e.native_position,b=observer[0].native_position,distance=Math.hypot(a.X-b.X,a.Y-b.Y,a.Z-b.Z);
    if(!Number.isFinite(o.distance_3d_units)||Math.abs(distance-o.distance_3d_units)>1e-7||distance>=p.radius_units)continue;
    ids.add(o.id);
    const recipients=own.map(p=>String(p.steam_id)).sort(order).map(player_id=>({player_id,
      kind:player_id===who?'individual_estimate':'simulated_team_communication',reception:'possible',availability_tick:when}));
    const region=resolveReplayPlace({x:a.X,y:a.Y,z:a.Z},mapName);
    rows.push({id:o.id,observer_id:who,kind:p.family,profile_hash:p.hash,source_side:e.emitter_side,
      side_status:'native_origin_estimate_not_recognition',region:{status:region.reference_id?'compatible_region_estimate':'map_reference_unavailable',
        reference_id:region.reference_id,candidates:region.candidates.map(c=>({id:c.id,label:c.label})),build_compatibility:'unverified'},
      observation_tick:when,availability_tick:when,status:'estimated_possible_reception',distance_3d_units:distance,
      radius_units:p.radius_units,radius_basis:p.radius_basis,
      source:{kind:'go_calculated_sound',reference:o.id,emission_reference:e.id,native_source:e.source,catalog_id:catalog.catalog_id,catalog_sha256:SOUND_CATALOG_SHA256},
      recipient_basis:{frame_tick:basis.tick,present_player_ids:recipients.map(r=>r.player_id)},recipients});
    if (completeHistory && availableKnowledge && p.family === 'grenade') {
      const observation = rows.at(-1);
      if (p.event === 'Flashbang.Explode' || p.event === 'Flashbang.ExplodeDistant') {
        observation.sound_cue = 'flashbang_detonation';
      } else if (p.event.endsWith('.Bounce')) {
        observation.sound_cue = 'grenade_bounce';
      }
      if (observation.sound_cue) observation.sound_cue_basis = 'native_profile_estimate';
    }
    if(availablePositions){
      // Use the sound's actual origin, not its owner's position. A remote
      // explosion can be audible while its thrower is elsewhere or dead.
      Object.assign(rows.at(-1),{source_position:{x:a.X,y:a.Y,z:a.Z},receiver_position:{x:b.X,y:b.Y,z:b.Z}});
    }
  }
  rows.sort((a,b)=>a.observation_tick-b.observation_tick||order(a.id,b.id));
  return {rows,frames,start,valid};
}

export function createReplaySoundInformationProjector(round,side,mapName,options={}) {
  const knowledge=options.availableKnowledge===true,positions=knowledge||options.availablePositions===true;
  const {rows,frames,start,valid}=soundRows(round,side,mapName,{
    availablePositions:positions,availableKnowledge:knowledge,completeHistory:options.completeHistory===true,
  });
  if(knowledge)locateActors(rows,round);
  return tick=>{
    const prefix=rows.filter(o=>o.availability_tick<=tick),kept=new Set(recent(prefix));
    const known=[...new Set(frames.filter(f=>f.tick<=tick).flatMap(f=>f.players.filter(p=>p.team===side).map(p=>String(p.steam_id))))].sort(order);
    const by_player=known.map(player_id=>{
      const received=prefix.filter(o=>o.recipients.some(r=>r.player_id===player_id));
      const retained=rows=>options.completeHistory===true?rows.map(o=>o.id).sort(order):recent(rows);
      const individual_signal_ids=retained(received.filter(o=>o.observer_id===player_id));
      const possible_shared_signal_ids=retained(received.filter(o=>o.observer_id!==player_id));
      [...individual_signal_ids,...possible_shared_signal_ids].forEach(id=>kept.add(id));
      return {player_id,individual_signal_ids,possible_shared_signal_ids};
    });
    return structuredClone({schema_id:knowledge?'stratai.replay_sound_information@3':positions?'stratai.replay_sound_information@2':SOUND_INFORMATION_SCHEMA,
      ...(positions?{position_model:SOUND_POSITION_MODEL}:{}),side,round_start_tick:start,
      ...(knowledge?{localization_model:SOUND_LOCALIZATION_MODEL}:{}),
      source_status:valid?'estimated_source_supplied':'unavailable',catalog_id:catalog.catalog_id,catalog_sha256:SOUND_CATALOG_SHA256,
      communication_model:'immediate_simulated_possible_reception',reception_status:'possible_not_confirmed',
      geometry_model:'native_points_euclidean_3d_no_visual_occlusion',build_compatibility:'unverified',
      perception:{listening:'unknown',identity:'unknown',enemy_count:'unknown',exact_position:'unknown',current_enemy_position:'unknown',masking:'unknown'},
      observations:options.completeHistory===true?prefix:prefix.filter(o=>kept.has(o.id)),by_player});
  };
}

// Review-only demo overlay, explicitly excluded from the factual/model packet.
// The point is the actor's snapshot at emission, never a later player position.
// 1.5 seconds is a display lifetime, not a claim about knowledge or audibility.
export function createReplaySoundReviewProjector(round,side,mapName,options={}) {
  if(options.availableKnowledge===true) {
    const project=createReplaySoundInformationProjector(round,side,mapName,{availableKnowledge:true});
    return (tick,tickRate)=>{
      if(!Number.isFinite(tick)||!Number.isFinite(tickRate)||tickRate<=0)return [];
      const latest=new Map();
      for(const row of project(tick).observations) {
        const age_seconds=(tick-row.observation_tick)/tickRate;
        if(age_seconds>1.5)continue;
        const l=row.emitter_location,located=l.status==='located';
        const id=located?l.contact_id:`sound-origin:${row.source.emission_reference}`;
        latest.set(id,{id,...(located?l.position:row.source_position),side:row.source_side,kind:row.kind,
          observation_tick:row.observation_tick,emission_reference:row.source.emission_reference,
          position_basis:located?l.basis:SOUND_POSITION_MODEL,reception:row.status,age_seconds});
      }
      return [...latest.values()];
    };
  }
  const {rows}=soundRows(round,side,mapName);
  const emissions=new Map((round?.sound_information?.emissions||[]).map(e=>[e.id,e]));
  const actors=new Map(),points=[];
  for(const row of rows) {
    const e=emissions.get(row.source.emission_reference);
    if(!['T','CT'].includes(e.emitter_side)||!e.emitter_id||String(e.emitter_id)==='0')continue;
    const actor=e.native_observers.filter(p=>String(p.player_id)===String(e.emitter_id));
    if(actor.length!==1||actor[0].side!==e.emitter_side||!actor[0].alive||!point(actor[0].native_position))continue;
    if(!actors.has(String(e.emitter_id)))actors.set(String(e.emitter_id),`sound-marker:${actors.size+1}`);
    const a=actor[0].native_position;
    points.push({id:actors.get(String(e.emitter_id)),x:a.X,y:a.Y,z:a.Z,side:e.emitter_side,kind:row.kind,
      observation_tick:row.observation_tick,emission_reference:e.id,
      position_basis:'demo_emitter_at_sound_tick',reception:'estimated_possible_reception'});
  }
  return (tick,tickRate)=>{
    if(!Number.isFinite(tick)||!Number.isFinite(tickRate)||tickRate<=0)return [];
    const latest=new Map();
    for(const p of points) {
      const age_seconds=(tick-p.observation_tick)/tickRate;
      if(age_seconds>=0&&age_seconds<=1.5)latest.set(p.id,{...p,age_seconds});
    }
    return [...latest.values()];
  };
}
