import {describe,it,expect} from 'vitest';
import catalog from '../../../../../backend/go-service/pkg/sound/cs2_profiles.json';
import {createReplaySoundInformationProjector,createReplaySoundReviewProjector,SOUND_CATALOG_SHA256} from './replaySoundInformation';

function fixture(side='T',event='Base.Footstep'){
  const p=catalog.events.find(p=>p.event===event),opposite=side==='T'?'CT':'T';
  return {start_tick:100,events:[],frames:[{tick:100,players:[{steam_id:'1',team:side,alive:true}]}],sound_information:{
    schema_id:'stratai.calculated_sound_information@1',producer:'go.replay.native_sound_profile_3d_v1',
    catalog_id:catalog.catalog_id,catalog_sha256:SOUND_CATALOG_SHA256,
    emissions:[{id:'sound-emission:1',tick:100,availability_tick:100,profile:p.event,family:p.family,
      source:'net.CMsgSosStartSoundEvent',position_source:'native_sos_public.position',native_sound_hash:p.hash,
      native_position:{X:0,Y:0,Z:100},emitter_id:'99',emitter_side:opposite,radius_units:p.radius_units,radius_basis:p.radius_basis,
      native_observers:[{player_id:'1',side,alive:true,native_position:{X:0,Y:0,Z:0}},
        {player_id:'99',side:opposite,alive:true,native_position:{X:20,Y:30,Z:110}}]}],
    observations:[{id:'sound-observation:1',emission_id:'sound-emission:1',observer_id:'1',observer_side:side,
      tick:100,availability_tick:100,distance_3d_units:100,status:'estimated_possible_reception'}]}};
}
const project=(raw,side='T')=>createReplaySoundInformationProjector(raw,side,'de_mirage',{availableKnowledge:true});
function add(raw,id,actor='99',tick=100){
  const e=structuredClone(raw.sound_information.emissions[0]);
  Object.assign(e,{id:`sound-emission:${id}`,tick,availability_tick:tick,emitter_id:actor});
  e.native_observers[1].player_id=actor;e.native_observers[1].native_position.X=id*20;
  raw.sound_information.emissions.push(e);
  raw.sound_information.observations.push({...raw.sound_information.observations[0],id:`sound-observation:${id}`,emission_id:e.id,tick,availability_tick:tick});
}

describe('IC100 available actor locations under admitted sound',()=>{
  it.each(['c4.initiate','c4.plantquiet','c4.disarmfinish','c4.draw.beep','Player.Respawn','SprayCan.Shake','SprayCan.Paint',
    'Default.NearlyEmpty','Default.ClipEmpty_Rifle','Default.ClipEmpty_Pistol','Healthshot.Success','Healthshot.Prepare'])('preserves an actor-attached %s without a visual requirement',event=>{
    const raw=fixture('T',event),e=raw.sound_information.emissions[0];
    expect(project(raw)(100).observations[0].emitter_location.status).toBe('located');
    e.native_observers.pop();
    expect(project(raw)(100).observations[0].emitter_location.reason).toBe('native_actor_unavailable');
    e.position_source='unknown';
    expect(project(raw)(100).observations[0].emitter_location.reason).toBe('not_actor_attached_source');
  });
  it.each(['T','CT'])('delivers the actual opposing actor at emission to %s, outside visual contact',side=>{
    const raw=fixture(side),before=JSON.stringify(raw),out=project(raw,side)(100),row=out.observations[0];
    expect(out.schema_id).toBe('stratai.replay_sound_information@3');
    expect(row.emitter_location).toEqual({status:'located',contact_id:'audible-contact:1',position:{x:20,y:30,z:110},
      basis:'native_player_at_admitted_sound_tick',emission_position_source:'native_sos_public.position'});
    expect(row.source_position).toEqual({x:0,y:0,z:100});
    expect(JSON.stringify(out)).not.toContain('emitter_id');expect(JSON.stringify(out)).not.toContain('"99"');
    expect(JSON.stringify(raw)).toBe(before);
  });
  it('retains distinct native actors even for simultaneous sounds in the same region',()=>{
    const raw=fixture();add(raw,2,'98');const rows=project(raw)(100).observations;
    expect(rows).toHaveLength(2);expect(new Set(rows.map(r=>r.emitter_location.contact_id)).size).toBe(2);
  });
  it('multiple receivers share one opaque actor location',()=>{
    const raw=fixture();raw.frames[0].players.push({steam_id:'2',team:'T',alive:true});
    raw.sound_information.emissions[0].native_observers.push({player_id:'2',side:'T',alive:true,native_position:{X:0,Y:0,Z:0}});
    raw.sound_information.observations.push({...raw.sound_information.observations[0],id:'sound-observation:2',observer_id:'2'});
    const rows=project(raw)(100).observations;expect(rows).toHaveLength(2);
    expect(rows[0].emitter_location).toEqual(rows[1].emitter_location);
  });
  it('updates only from admitted emissions, preserving contact identity and earlier cuts',()=>{
    const raw=fixture();add(raw,2,'99',116);
    raw.frames.push({tick:117,players:[{steam_id:'1',team:'T',alive:true},{steam_id:'99',team:'CT',x:9999,y:9999,z:9999,alive:true}]});
    const p=project(raw);expect(p(99).observations).toEqual([]);
    expect(p(100).observations[0].emitter_location.position.x).toBe(20);
    expect(p(164).observations.at(-1).emitter_location).toMatchObject({contact_id:'audible-contact:1',position:{x:40,y:30,z:110}});
    expect(p(100).observations[0].emitter_location.position.x).toBe(20);
  });
  it('keeps an audible remote explosion without locating its distant owner',()=>{
    const raw=fixture('T','Flashbang.Explode'),row=project(raw)(100).observations[0];
    expect(row.source_position).toEqual({x:0,y:0,z:100});
    expect(row.emitter_location).toEqual({status:'unavailable',reason:'not_actor_attached_source'});
    const map=createReplaySoundReviewProjector(raw,'T','de_mirage',{availableKnowledge:true})(100,64);
    expect(map).toEqual([expect.objectContaining({x:0,y:0,z:100,position_basis:'native_sound_origin_under_calculated_reception'})]);
    expect(map[0].id).toBe('sound-origin:sound-emission:1');
  });
  it('uses a native actor-attached grenade handling signal without requiring visual contact',()=>{
    const row=project(fixture('T','Grenade.PreThrow.Gear'))(100).observations[0];
    expect(row.emitter_location.position).toEqual({x:20,y:30,z:110});
  });
  it.each(['missing','duplicate','nonfinite','wrong-side'])('abstains actor location for %s evidence but retains the admitted sound',kind=>{
    const raw=fixture(),e=raw.sound_information.emissions[0];
    if(kind==='missing')e.native_observers.pop();
    if(kind==='duplicate')e.native_observers.push(structuredClone(e.native_observers[1]));
    if(kind==='nonfinite')e.native_observers[1].native_position.X=NaN;
    if(kind==='wrong-side')e.native_observers[1].side='T';
    const row=project(raw)(100).observations[0];
    expect(row.source_position).toEqual({x:0,y:0,z:100});expect(row.emitter_location.status).toBe('unavailable');
  });
  it('does not change either older contract when the new policy is unused',()=>{
    const raw=fixture(),old=JSON.stringify(createReplaySoundInformationProjector(raw,'T','de_mirage')(100));
    const origins=JSON.stringify(createReplaySoundInformationProjector(raw,'T','de_mirage',{availablePositions:true})(100));
    project(raw)(100);
    expect(JSON.stringify(createReplaySoundInformationProjector(raw,'T','de_mirage')(100))).toBe(old);
    expect(JSON.stringify(createReplaySoundInformationProjector(raw,'T','de_mirage',{availablePositions:true})(100))).toBe(origins);
    expect(origins).not.toContain('emitter_location');
  });
  it.each(['Flashbang.Bounce','Molotov.Loop','WeaponMagazine.ImpactHard','Door.wood_full_open'])('keeps %s remote/object effects as origins',event=>{
    const row=project(fixture('T',event))(100).observations[0];
    expect(row.emitter_location).toEqual({status:'unavailable',reason:'not_actor_attached_source'});
  });
  it('keeps a player death sound location even when the emitter is no longer alive',()=>{
    const raw=fixture('T','Player.Death');raw.sound_information.emissions[0].native_observers[1].alive=false;
    expect(project(raw)(100).observations[0].emitter_location.status).toBe('located');
  });
  it('does not number contacts from earlier inaudible or later native actors',()=>{
    const raw=fixture();add(raw,2,'98',101);add(raw,3,'97',99);
    raw.sound_information.emissions[2].native_position.Z=99999;
    expect(project(raw)(100).observations[0].emitter_location.contact_id).toBe('audible-contact:1');
    const causal=structuredClone(raw);causal.sound_information.emissions.splice(1);causal.sound_information.observations.splice(1);
    expect(project(raw)(100)).toEqual(project(causal)(100));
  });
  it('does not attribute an unknown position-source route to the actor',()=>{
    const raw=fixture();raw.sound_information.emissions[0].position_source='owner_current_position';
    expect(project(raw)(100).observations[0].emitter_location.status).toBe('unavailable');
  });
});
