"""IC100: preserve legitimate knowledge and distinguish a player from a remote effect."""
from copy import deepcopy
import importlib
import json

import pytest

from ai_coach.tests.test_replay_available_sound import packet as origin_packet
from ai_coach.interpretation.replay_contextual_reading import ContextualReadingSession


def packet():
    data=origin_packet();data['schema_id']='stratai.replay_context_input@11'
    for view in data['views']:
        view['schema_id']='stratai.team_replay_projection@13'
        sound=view['sound_information'];sound['schema_id']='stratai.replay_sound_information@3'
        sound['localization_model']='native_player_at_admitted_actor_sound@1'
        for row in sound['observations']:
            row['emitter_location']=dict(status='located',contact_id='audible-contact:1',position=dict(x=1100,y=20,z=40),
                basis='native_player_at_admitted_sound_tick',emission_position_source='native_sos_public.position')
    return data


def test_model_and_human_evidence_receive_actual_actor_location_with_its_source_and_date():
    from ai_coach.datasets.replay_review_presentation import review_evidence
    data=packet();view=ContextualReadingSession(data).consultation().initial()
    signal=next(f for f in view['situation'] if f['key']=='sound_signal')
    assert signal['value']['emitter_location']['position']==dict(x=1100,y=20,z=40)
    assert signal['value']['source_position']==dict(x=1099,y=0,z=0)
    assert signal['value']['observation_tick']==12 and signal['value']['age_seconds']==0.0625
    assert view['available_knowledge_model']=='available_player_team_knowledge@1'
    assert 'receiver_position' not in json.dumps(view) and 'native_observers' not in json.dumps(view)
    assert review_evidence(data)['samples'][-1]['facts']==view['situation']


def test_all_existing_factual_families_are_preserved_with_the_new_sound_knowledge():
    older=ContextualReadingSession(origin_packet()).consultation().initial()
    newer=ContextualReadingSession(packet()).consultation().initial()
    # The sound policy/contents change deliberately; other facts and events survive exactly.
    keep=lambda v:[f for f in v['situation'] if not f['key'].startswith('sound') and f['key']!='possible_sound_information']
    assert keep(newer)==keep(older) and newer['events']==older['events']
    assert newer['own_context_history']==older['own_context_history']


@pytest.mark.parametrize('mutation',['bool','missing-z','foreign-side','remote-profile','native-id','future-basis','unknown-status'])
def test_actor_location_boundary_rejects_invalid_or_unjustified_assertions(mutation):
    data=packet();row=data['views'][0]['sound_information']['observations'][0];loc=row['emitter_location']
    if mutation=='bool':loc['position']['x']=True
    elif mutation=='missing-z':del loc['position']['z']
    elif mutation=='foreign-side':row['source_side']='unknown'
    elif mutation=='remote-profile':
        from ai_coach.interpretation.replay_sound_information import CATALOG
        profile=next(p for p in CATALOG['events'] if p['event']=='Flashbang.Explode')
        row.update(profile_hash=profile['hash'],kind=profile['family'],radius_units=profile['radius_units'],radius_basis=profile['radius_basis'])
    elif mutation=='native-id':loc['emitter_id']='99'
    elif mutation=='future-basis':loc['observation_tick']=17
    else:loc['status']='recognized_enemy'
    with pytest.raises(ValueError):ContextualReadingSession(data)


def test_unavailable_actor_does_not_erase_an_admitted_sound_origin():
    data=packet();data['views'][0]['sound_information']['observations'][0]['emitter_location']={
        'status':'unavailable','reason':'native_actor_unavailable'}
    signal=next(f for f in ContextualReadingSession(data).consultation().initial()['situation'] if f['key']=='sound_signal')
    assert signal['value']['source_position']==dict(x=1099,y=0,z=0)
    assert signal['value']['emitter_location']['status']=='unavailable'


def test_fake_client_roundtrip_uses_the_general_knowledge_policy_without_running_a_model():
    from ai_coach.interpretation import context_comparison_ollama as local
    from ai_coach.tests.test_context_comparison_ollama import FakeClient
    from ai_coach.tests.test_replay_contextual_reading import decision
    session=ContextualReadingSession(packet());selected=decision(session.consultation())
    client=FakeClient([dict(action='finish',indices=[],reading=selected)])
    result=local.interpret(session,client,version=local.CONTEXTUAL_VERSION)
    assert result['status']=='mechanically_valid' and local.verify_replay(session,result)['causal_replay']
    assert 'IC100' in client.bodies[0]['messages'][0]['content']
    assert 'emitter_location' in json.dumps(client.bodies) and 'receiver_position' not in json.dumps(client.bodies)
    assert result['external_calls']==0 and result['training_allowed'] is False


def test_same_emission_cannot_change_actor_point_between_receivers():
    from ai_coach.interpretation.replay_sound_information import checked_sound_information
    view=packet()['views'][0];sound=view['sound_information'];second=deepcopy(sound['observations'][0])
    second['id']='sound-observation:2';second['source']['reference']=second['id'];second['emitter_location']['position']['x']+=1
    sound['observations'].append(second)
    with pytest.raises(ValueError,match='emission changed'):checked_sound_information(view,{})


@pytest.mark.parametrize('module_name,class_name,version_name', [
    ('replay_contextual_reading','ContextualReadingSession','CONTEXTUAL_VERSION'),
    ('replay_grounded_reading','GroundedReadingSession','GROUNDED_VERSION'),
    ('replay_local_uncertainty','LocalUncertaintySession','LOCAL_UNCERTAINTY_VERSION'),
    ('replay_temporal_context','TemporalContextSession','TEMPORAL_CONTEXT_VERSION'),
    ('replay_premise_review','PremiseReviewSession','PREMISE_REVIEW_VERSION'),
    ('replay_contextual_decision','ContextualDecisionSession','CONTEXTUAL_DECISION_VERSION'),
])
def test_every_adapter_inherits_the_general_knowledge_policy(module_name,class_name,version_name):
    from ai_coach.interpretation import context_comparison_ollama as local
    module=importlib.import_module('ai_coach.interpretation.'+module_name)
    text=local.initial_messages(getattr(module,class_name)(packet()).consultation(),version=getattr(local,version_name))[0]['content']
    assert 'IC100' in text and 'emitter_location' in text
    assert 'not model evidence' not in ' '.join(text.split())


def test_fire_bullets_cannot_localize_a_footstep_even_with_a_valid_position_source():
    data=packet();row=data['views'][0]['sound_information']['observations'][0]
    row['source']['native_source']='net.CMsgTEFireBullets'
    row['emitter_location']['emission_position_source']='native_fire_ent_origin'
    with pytest.raises(ValueError,match='sound source family'):ContextualReadingSession(data)


@pytest.mark.parametrize('event',['c4.initiate','c4.plantquiet','c4.disarmfinish','c4.draw.beep','Player.Respawn',
    'SprayCan.Shake','SprayCan.Paint','Default.NearlyEmpty','Default.ClipEmpty_Rifle','Default.ClipEmpty_Pistol',
    'Healthshot.Success','Healthshot.Prepare'])
def test_explicit_actor_local_profiles_reach_the_protected_reader(event):
    from ai_coach.interpretation.replay_sound_information import CATALOG
    data=packet();row=data['views'][0]['sound_information']['observations'][0]
    profile=next(p for p in CATALOG['events'] if p['event']==event)
    distance=min(10,profile['radius_units']/2)
    row.update(kind=profile['family'],profile_hash=profile['hash'],radius_units=profile['radius_units'],
        radius_basis=profile['radius_basis'],source_position=dict(x=distance,y=0,z=0),distance_3d_units=distance)
    facts=ContextualReadingSession(data).consultation().initial()['situation']
    assert next(f for f in facts if f['key']=='sound_signal')['value']['emitter_location']['status']=='located'
    row['emitter_location']['emission_position_source']='unknown'
    with pytest.raises(ValueError,match='emitter attribution'):ContextualReadingSession(data)
