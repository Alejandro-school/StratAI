import {describe,it,expect} from 'vitest';
import catalog from '../../../../../backend/go-service/pkg/sound/cs2_profiles.json';
import {createReplaySoundInformationProjector,SOUND_CATALOG_SHA256} from './replaySoundInformation';

function fixture(side='T'){
  const p=catalog.events.find(p=>p.event==='Base.Footstep'),other=side==='T'?'CT':'T';
  return {start_tick:100,events:[],frames:[{tick:100,players:[{steam_id:'1',team:side,alive:true}]}],
    sound_information:{schema_id:'stratai.calculated_sound_information@1',producer:'go.replay.native_sound_profile_3d_v1',
      catalog_id:catalog.catalog_id,catalog_sha256:SOUND_CATALOG_SHA256,
      emissions:[{id:'sound-emission:1',tick:100,availability_tick:100,profile:p.event,family:p.family,
        source:'net.CMsgSosStartSoundEvent',native_sound_hash:p.hash,native_position:{X:0,Y:0,Z:100},
        emitter_id:'99',emitter_side:other,radius_units:p.radius_units,radius_basis:p.radius_basis,
        native_observers:[{player_id:'1',side,alive:true,native_position:{X:0,Y:0,Z:0}},
          {player_id:'99',side:other,alive:true,native_position:{X:900,Y:800,Z:100}}]}],
      observations:[{id:'sound-observation:1',emission_id:'sound-emission:1',observer_id:'1',observer_side:side,
        tick:100,availability_tick:100,distance_3d_units:100,status:'estimated_possible_reception'}]}};
}
const project=(round,side='T')=>createReplaySoundInformationProjector(round,side,'de_mirage',{availablePositions:true});

describe('available sound origins: opt-in, causal and distinct from actor positions',()=>{
  it.each(['T','CT'])('supplies the sound origin to %s without native actor identity or visual contact',side=>{
    const raw=fixture(side),before=JSON.stringify(raw),out=project(raw,side)(100);
    expect(out.schema_id).toBe('stratai.replay_sound_information@2');
    expect(out.position_model).toBe('native_sound_origin_under_calculated_reception');
    expect(out.observations[0].source_position).toEqual({x:0,y:0,z:100});
    expect(out.observations[0].receiver_position).toEqual({x:0,y:0,z:0});
    expect(JSON.stringify(out)).not.toContain('emitter_id');
    expect(JSON.stringify(raw)).toBe(before);
  });
  it('does not require or reveal a distant/dead actor for an audible remote sound',()=>{
    const raw=fixture();raw.sound_information.emissions[0].native_observers.pop();
    expect(project(raw)(100).observations[0].source_position).toEqual({x:0,y:0,z:100});
  });
  it.each(['outside','boundary','dead','future','silent','wrong-catalog','forged-distance'])('abstains for %s',kind=>{
    const raw=fixture(),e=raw.sound_information.emissions[0],o=raw.sound_information.observations[0];
    if(kind==='outside'||kind==='boundary'){e.native_position.Z=e.radius_units+(kind==='outside'?1:0);o.distance_3d_units=e.native_position.Z;}
    if(kind==='dead')raw.events=[{type:'kill',tick:100,victim_id:'1'}];
    if(kind==='future'){e.tick=e.availability_tick=101;o.tick=o.availability_tick=101;}
    if(kind==='silent')e.native_volume=0;
    if(kind==='wrong-catalog')raw.sound_information.catalog_sha256='0'.repeat(64);
    if(kind==='forged-distance')o.distance_3d_units=1;
    expect(project(raw)(100).observations).toEqual([]);
  });
  it('never moves a dated point from later player frames and keeps legacy output unchanged',()=>{
    const raw=fixture(),legacy=JSON.stringify(createReplaySoundInformationProjector(raw,'T','de_mirage')(100));
    raw.frames.push({tick:164,players:[{steam_id:'1',team:'T',alive:true},{steam_id:'99',team:'CT',alive:true,x:9999}]});
    const p=project(raw);expect(p(99).observations).toEqual([]);
    expect(p(164).observations[0].source_position).toEqual({x:0,y:0,z:100});
    expect(p(100).observations[0].observation_tick).toBe(100);
    expect(JSON.stringify(createReplaySoundInformationProjector(raw,'T','de_mirage')(100))).toBe(legacy);
    expect(legacy).not.toContain('source_position');
  });
});
