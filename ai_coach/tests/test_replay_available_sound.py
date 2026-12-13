"""Native coordinates model available sound, never an oracle for silent enemies."""
import json
from copy import deepcopy
import importlib

import pytest

from ai_coach.tests.test_replay_sound_information import packet as legacy_packet
from ai_coach.interpretation.replay_contextual_reading import ContextualReadingSession


def packet():
    data = legacy_packet()
    data['schema_id'] = 'stratai.replay_context_input@10'
    for view in data['views']:
        view['schema_id'] = 'stratai.team_replay_projection@12'
        sound = view['sound_information']
        sound['schema_id'] = 'stratai.replay_sound_information@2'
        sound['position_model'] = 'native_sound_origin_under_calculated_reception'
        for row in sound['observations']:
            row.update(source_position={'x':1099,'y':0,'z':0}, receiver_position={'x':0,'y':0,'z':0})
    return data


def test_model_receives_dated_admitted_origin_but_not_audit_receiver_or_identity():
    access = ContextualReadingSession(packet()).consultation()
    view = access.initial()
    sound = next(f for f in view['situation'] if f['key']=='sound_signal')
    assert sound['value']['source_position'] == {'x':1099,'y':0,'z':0}
    assert sound['status'] == 'estimated' and sound['value']['observation_tick'] == 12
    assert sound['value']['position_basis'] == 'native_sound_origin_under_calculated_reception'
    text = json.dumps(view)
    assert 'receiver_position' not in text and 'emitter_id' not in text and 'native_observers' not in text
    assert sound['value']['age_seconds'] == (packet()['cut_tick']-12)/packet()['tick_rate'] == 0.0625
    assert view['available_knowledge_model'] == 'own_actions_and_admitted_sound_origins@1'


@pytest.mark.parametrize('kind',['x-bool','x-string','x-nan','missing-z','distance','radius','identity','future','wrong-model','legacy-envelope'])
def test_new_contract_rejects_invalid_geometry_causality_and_legacy_mixing(kind):
    data = packet();view = data['views'][0];sound = view['sound_information'];row = sound['observations'][0]
    if kind=='x-bool': row['source_position']['x'] = True
    if kind=='x-string': row['source_position']['x'] = '1099'
    if kind=='x-nan': row['source_position']['x'] = float('nan')
    if kind=='missing-z': del row['receiver_position']['z']
    if kind=='distance': row['source_position']['x'] = 100
    if kind=='radius': row['source_position']['x'] = row['distance_3d_units'] = row['radius_units']
    if kind=='identity': row['emitter_id'] = '3'
    if kind=='future': row['availability_tick'] += 1
    if kind=='wrong-model': sound['position_model'] = 'exact_enemy_vision'
    if kind=='legacy-envelope': data['schema_id']='stratai.replay_context_input@9';view['schema_id']='stratai.team_replay_projection@11'
    with pytest.raises(ValueError): ContextualReadingSession(data)


def test_legacy_facts_keep_the_existing_sound_policy_and_no_native_points():
    access = ContextualReadingSession(legacy_packet()).consultation()
    assert 'source_position' not in json.dumps(access.initial())
    assert 'available_knowledge_model' not in access.initial()


def test_local_adapter_selects_the_agreed_prompt_without_running_a_model():
    from ai_coach.interpretation import context_comparison_ollama as local
    newer = local.initial_messages(ContextualReadingSession(packet()).consultation(), version=local.CONTEXTUAL_VERSION)
    older = local.initial_messages(ContextualReadingSession(legacy_packet()).consultation(), version=local.CONTEXTUAL_VERSION)
    assert 'Delivered source_position' in newer[0]['content']
    assert 'Sound map-only native points are not model evidence.' not in newer[0]['content']
    assert 'Sound map-only native points are not model evidence.' in older[0]['content']


@pytest.mark.parametrize('module_name,class_name,version_name', [
    ('replay_contextual_reading','ContextualReadingSession','CONTEXTUAL_VERSION'),
    ('replay_grounded_reading','GroundedReadingSession','GROUNDED_VERSION'),
    ('replay_local_uncertainty','LocalUncertaintySession','LOCAL_UNCERTAINTY_VERSION'),
    ('replay_temporal_context','TemporalContextSession','TEMPORAL_CONTEXT_VERSION'),
    ('replay_premise_review','PremiseReviewSession','PREMISE_REVIEW_VERSION'),
    ('replay_contextual_decision','ContextualDecisionSession','CONTEXTUAL_DECISION_VERSION'),
])
def test_all_adapter_variants_use_available_sound_only_for_the_new_input(module_name,class_name,version_name):
    from ai_coach.interpretation import context_comparison_ollama as local, replay_model_context as wire
    module = importlib.import_module('ai_coach.interpretation.'+module_name)
    session_type = getattr(module,class_name)
    new = local.initial_messages(session_type(packet()).consultation(),version=getattr(local,version_name))[0]['content']
    old = local.initial_messages(session_type(legacy_packet()).consultation(),version=getattr(local,version_name))[0]['content']
    assert 'Delivered source_position' in new
    assert 'not model evidence' not in ' '.join(new.split())
    assert old == module.PROMPT+'\n'+wire.TEMPLATE_INSTRUCTIONS


def test_fake_client_exercises_the_actual_adapter_without_a_model():
    from ai_coach.interpretation import context_comparison_ollama as local
    from ai_coach.tests.test_context_comparison_ollama import FakeClient
    from ai_coach.tests.test_replay_contextual_reading import decision
    session = ContextualReadingSession(packet())
    selected = decision(session.consultation())
    client = FakeClient([dict(action='finish',indices=[],reading=selected)])
    result = local.interpret(session,client,version=local.CONTEXTUAL_VERSION)
    assert result['status']=='mechanically_valid' and local.verify_replay(session,result)['causal_replay']
    assert result['external_calls']==result['provider_cost_usd']==0
    assert result['training_allowed'] is result['product_supported'] is False
    assert 'source_position' in json.dumps(client.bodies)


@pytest.mark.parametrize('other_sample',[False,True])
def test_one_emission_cannot_move_between_receivers_or_samples(other_sample):
    from ai_coach.interpretation.replay_sound_information import checked_sound_information
    view = packet()['views'][0];sound=view['sound_information'];previous={}
    if other_sample: checked_sound_information(view,previous)
    second=deepcopy(sound['observations'][0]);second['id']='sound-observation:2'
    second['source']['reference']=second['id']
    second['source_position']['x']+=1000;second['receiver_position']['x']+=1000
    # Per-observation distance remains valid. The emission itself contradicts its source.
    if other_sample: sound['observations']=[]
    sound['observations'].append(second)
    for player in sound['by_player']:
        mode='individual_signal_ids' if player['player_id']=='1' else 'possible_shared_signal_ids'
        player[mode]=[second['id']]
    with pytest.raises(ValueError,match='emission changed'):
        checked_sound_information(view,previous)


def test_own_smoke_is_available_to_the_model_without_a_visual_contact():
    data = packet();view = data['views'][0];tick=view['availability_tick']
    view['events'].append(dict(id='smoke-start',type='utility_start',tick=12,availability_tick=12,
        actor_id='1',actor_team='T',utility_type='smoke',projectile_id='4',knowledge='own_team_event',
        source={'kind':'demo_atomic_event','reference':'smoke-start','native_source':'SmokeStart'}))
    effect = dict(type='smoke',thrower_id='1',projectile_id='4',start_tick=12,x=2000,y=-1500,radius=144,
        observation_tick=tick,availability_tick=tick,knowledge='simulated_team_utility_tracking',
        source={'kind':'demo_effect_frame','reference':'frame:smoke:4'})
    view['frame']['active_effects'] = [effect]
    facts = ContextualReadingSession(data).consultation().initial()['situation']
    tracking = next(f for f in facts if f['key']=='own_utility_tracking')
    assert tracking['value']['active_effects'][0]['x'] == 2000
    assert tracking['status'] == 'simulated'


def test_new_review_forbids_legacy_kill_only_map_help_before_reading_it(tmp_path):
    from ai_coach.tests.test_replay_review_sessions import source
    from ai_coach.datasets.replay_review_sessions import start_review
    path, pin = source(tmp_path, packet(), 'input.json')
    root = tmp_path/'review';root.mkdir()
    with pytest.raises(ValueError, match='killfeed-only'):
        start_review(path,pin,root,map_source=tmp_path/'absent.json',map_hash='0'*64)
    assert not list(root.iterdir())
