from copy import deepcopy
import json

import pytest

from ai_coach.interpretation.replay_player_evidence import (
    build_player_evidence, resolve_player_evidence, restore_player_projection,
    resolve_player_candidates,
)


ROSTER = [{'player_id': str(i), 'team': side, 'name': f'P{i:02}'}
          for i, side in [(1, 'T'), (7, 'T'), (9, 'T'), (2, 'CT')]]
# The stable roster labels are T1, T2 (tracking 7), T3 (tracking 9).
# Tests deliberately avoid hard-coding the development-case roster.


def source():
    players = [{'steam_id': str(i), 'name': f'P{i:02}', 'team': 'T',
                'alive': True, 'health': 100, 'observation_tick': 100,
                'availability_tick': 100, 'knowledge': 'own_team_snapshot'} for i in [1, 7, 9]]
    frame = {'tick': 100, 'time_remaining': 90, 'players': players,
             'bomb': {'state': 'dropped', 'observation_tick': 100, 'availability_tick': 100},
             'projectiles': [{'id': 'smoke', 'thrower_id': '7', 'x': 8, 'y': 9,
                              'observation_tick': 100, 'availability_tick': 100,
                              'knowledge': 'simulated_team_utility_tracking'}]}
    return {'schema_id': 'stratai.team_replay_projection@14', 'round': 3, 'side': 'T', 'tick': 101,
            'availability_tick': 100, 'history_policy': 'all_admitted_observations',
            'frame': frame, 'frames': [deepcopy(frame)], 'events': [], 'deaths': [],
            'information': {'observations': [], 'contacts': []},
            'sound_information': {'observations': []}, 'utility_information': {'observations': []}}


def observation(who, oid):
    return {'id': oid, 'observer_id': who, 'observation_tick': 99, 'availability_tick': 99,
            'position': {'x': 10, 'y': 20}, 'status': 'estimated',
            'recipients': [{'player_id': '7', 'availability_tick': 99,
                            'reception': 'origin' if who == '7' else 'possible'}]}


def build(data=None, **kwargs):
    return build_player_evidence(data or source(), ROSTER, target_player_id='7',
                                 source_alias='case', **kwargs)


def absent_after_death():
    data = source()
    data['tick'] = 103
    later = deepcopy(data['frame'])
    later['tick'] = 102
    later['players'] = [p for p in later['players'] if p['steam_id'] != '7']
    data['frame'] = later
    data['frames'].append(deepcopy(later))
    data['events'] = [{'id': 'public-kill', 'type': 'kill', 'tick': 101,
                       'availability_tick': 101, 'victim_id': '7', 'victim_team': 'T',
                       'knowledge': 'public_killfeed',
                       'source': {'kind': 'demo_kill_event', 'reference': 'public-kill'}}]
    return data


def test_discovery_keeps_all_history_when_dead_entity_is_absent_at_round_end():
    data = absent_after_death()
    result = build(data, purpose='discovery')
    life = result['model_input']['target_life']
    assert life == {'snapshot_alive': None, 'snapshot_tick': 102,
                    'public_death_tick': 101, 'can_act': False,
                    'presence_status': 'absent_after_public_death'}
    assert restore_player_projection(result) == data
    own = [r for r in result['model_input']['records'] if r['access'] == 'self_state']
    assert own and all(r['observation_tick'] == 100 for r in own)
    assert resolve_player_candidates(result, [own[0]['evidence_id']])[0]['cut_tick'] == 100


def test_absent_protagonist_cannot_receive_judgment_even_with_a_public_death():
    with pytest.raises(ValueError, match='target must be present'):
        build(absent_after_death(), purpose='judgment')


@pytest.mark.parametrize('kind', ['none', 'conditional'])
def test_absent_discovery_needs_an_admitted_public_death_not_a_guess(kind):
    data = absent_after_death()
    if kind == 'none':
        data['events'] = []
    else:
        data['events'][0]['knowledge'] = 'simulated_team_communication'
    with pytest.raises(ValueError, match='target must be present'):
        build(data, purpose='discovery')


def records(result, kind):
    return [r for r in result['model_input']['records'] if r['kind'] == kind]


def test_player_context_separates_self_from_collective_states_and_restores_exact_source():
    data = source(); before = deepcopy(data); result = build(data)
    packet = result['model_input']
    assert packet['target_label'] == 'T2' and 'source' not in packet
    rows = records(result, 'player_state')
    assert {r['record']['steam_id'] for r in rows if r['access'] == 'self_state'} == {'T2'}
    assert {r['record']['steam_id'] for r in rows if r['access'] == 'team_context_conditional'} == {'T1', 'T3'}
    assert restore_player_projection(result) == before and data == before


@pytest.mark.parametrize('channel', ['information', 'sound_information', 'utility_information'])
def test_direct_proxy_and_possible_message_are_distinct_and_keep_dates(channel):
    data = source(); data[channel]['observations'] = [observation('7', 'own'), observation('9', 'other')]
    result = build(data); rows = records(result, channel + '_observation')
    assert [r['access'] for r in rows] == ['individual_proxy', 'communication_conditional']
    assert all(r['recipient_id'] == 'T2' and r['availability_tick'] == 99 for r in rows)
    assert rows[0]['record']['status'] == 'estimated'
    assert rows[1]['record']['observer_id'] == 'T3'
    assert rows[1]['condition']


def test_information_without_a_target_receiver_is_local_only_not_model_knowledge():
    data = source(); row = observation('9', 'no-receiver'); row['recipients'] = []
    data['information']['observations'] = [row]
    result = build(data)
    assert not records(result, 'information_observation')
    assert any(e['reason'] == 'target_not_an_admitted_recipient' for e in result['bindings']['excluded'])
    assert restore_player_projection(result) == data


def test_own_utility_outside_los_and_historical_clock_survive_without_visual_contacts():
    result = build(); utility = records(result, 'projectiles')
    assert len(utility) == 1 and utility[0]['access'] == 'own_utility_tracking'
    assert utility[0]['record']['x'] == 8
    clock = result['model_input']['last_recorded_clock']
    assert clock['value_seconds'] == 90 and clock['age_seconds'] == 1 / 64
    assert clock['status'] == 'historical_display_not_current_exact'


def test_own_hurt_does_not_reveal_attacker_seen_only_by_teammate():
    data = source(); data['events'] = [{'id': 'hurt', 'type': 'player_hurt', 'tick': 100,
        'availability_tick': 100, 'actor_id': '2', 'actor_team': 'CT', 'weapon': 'm4a4',
        'victim_id': '7', 'health': 53, 'damage': 21,
        'observation': {'observer_id': '9', 'tick': 100}, 'knowledge': 'calculated_visual_event'}]
    result = build(data); own = records(result, 'self_damage')[0]
    assert own['record']['health'] == 53 and own['record']['damage'] == 21
    assert not {'actor_id', 'actor_team', 'weapon', 'observation'} & own['record'].keys()
    assert records(result, 'event')[0]['access'] == 'team_context_conditional'
    assert restore_player_projection(result) == data


def test_flash_effect_identifies_only_its_receiver_and_preserves_receipt_date():
    data = source()
    common = {'type': 'player_flashed', 'tick': 99, 'availability_tick': 100,
              'source': 'player_flashed', 'victim_team': 'T'}
    data['events'] = [dict(common, id='self-flash', victim_id='7', actor_id='2'),
                      dict(common, id='ally-flash', victim_id='9')]
    prepared = json.loads(json.dumps(build(data)))
    assert restore_player_projection(prepared) == data
    own, ally = records(prepared, 'event')
    assert (own['access'], own['observation_tick'], own['availability_tick']) == ('self_state', 99, 100)
    assert 'actor_id' not in own['record']
    assert ally['access'] == 'communication_conditional'


def test_resolver_enforces_recipient_and_explicit_communication_dependencies():
    data = source(); data['sound_information']['observations'] = [observation('9', 'call')]
    result = build(data); eid = records(result, 'sound_information_observation')[0]['evidence_id']
    with pytest.raises(ValueError, match='conditional'): resolve_player_evidence(result, [eid], actor_label='T2')
    resolved = resolve_player_evidence(result, [eid], actor_label='T2', conditional_evidence_ids=[eid])
    assert resolved[0]['source_pointer'] == '/sound_information/observations/0'
    with pytest.raises(ValueError): resolve_player_evidence(result, [eid], actor_label='T3', conditional_evidence_ids=[eid])
    with pytest.raises(ValueError): resolve_player_evidence(result, ['invented'], actor_label='T2')


def test_death_between_frames_blocks_actions_but_not_retrospective_discovery():
    data = source(); data['events'] = [{'id': 'kill', 'type': 'kill', 'tick': 101,
        'availability_tick': 101, 'victim_id': '7', 'knowledge': 'public_killfeed'}]
    result = build(data)
    assert result['model_input']['target_life']['can_act'] is False
    with pytest.raises(ValueError, match='alive'): resolve_player_evidence(result, [], actor_label='T2')
    discovery = build(purpose='discovery')
    with pytest.raises(ValueError, match='discovery'): resolve_player_evidence(discovery, [], actor_label='T2')


def test_future_signals_tampering_and_wrong_perspective_are_rejected():
    data = source(); row = observation('7', 'future'); row['availability_tick'] = 102
    data['sound_information']['observations'] = [row]
    with pytest.raises(ValueError): build(data)
    data = source(); data['side'] = 'CT'
    with pytest.raises(ValueError): build(data)
    result = build(); result['model_input']['target_label'] = 'T3'
    with pytest.raises(ValueError): restore_player_projection(result)


def test_old_clock_is_not_discarded_and_old_signals_are_not_truncated():
    data = source(); row = observation('7', 'old'); row.update(observation_tick=1, availability_tick=1)
    row['recipients'][0]['availability_tick'] = 1; data['information']['observations'] = [row]
    result = build(data)
    assert records(result, 'information_observation')[0]['observation_tick'] == 1
    assert result['model_input']['last_recorded_clock']['observation_tick'] == 100


def test_later_teammate_contact_never_erases_the_targets_previous_observation():
    data = source(); own = observation('7', 'self-old'); other = observation('9', 'team-new')
    own.update(observation_tick=90, availability_tick=90); own['recipients'][0]['availability_tick'] = 90
    own['position']['x'] = 1; other['position']['x'] = 50
    data['information']['observations'] = [own, other]
    result = build(data); rows = records(result, 'information_observation')
    assert rows[0]['access'] == 'individual_proxy' and rows[0]['record']['position']['x'] == 1
    assert rows[1]['access'] == 'communication_conditional' and rows[1]['record']['position']['x'] == 50


def test_discovery_resolves_own_anchors_only_while_target_could_act():
    result = build(purpose='discovery')
    anchor = next(r for r in records(result, 'player_state') if r['access'] == 'self_state')
    candidates = resolve_player_candidates(result, [anchor['evidence_id']])
    assert candidates == [{'anchor_evidence_id': anchor['evidence_id'], 'cut_tick': 100}]
    other = next(r for r in records(result, 'player_state') if r['access'] != 'self_state')
    with pytest.raises(ValueError): resolve_player_candidates(result, [other['evidence_id']])
    with pytest.raises(ValueError): resolve_player_candidates(result, [anchor['evidence_id']] * 3)
    with pytest.raises(ValueError): resolve_player_candidates(build(), [anchor['evidence_id']])
    data = source(); data['events'] = [{'id': 'kill', 'type': 'kill', 'tick': 100,
        'victim_id': '7', 'knowledge': 'public_killfeed'}]
    dead = build(data, purpose='discovery')
    anchor = next(r for r in records(dead, 'player_state') if r['access'] == 'self_state')
    with pytest.raises(ValueError): resolve_player_candidates(dead, [anchor['evidence_id']])


def test_public_killfeed_cannot_expose_a_native_death_position():
    data = source(); data['events'] = [{'id': 'kill', 'type': 'kill', 'tick': 99,
        'victim_id': '2', 'knowledge': 'public_killfeed', 'x': 999, 'health': 0}]
    row = records(build(data), 'event')[0]
    assert 'x' not in row['record'] and 'health' not in row['record']


def test_collective_ids_and_parent_frames_are_never_individual_citations():
    result = build(); team = result['bindings']['team_context']
    eid = team['model_input']['source']['frame']['_evidence_id']
    with pytest.raises(ValueError): resolve_player_evidence(result, [eid], actor_label='T2')
    clock_id = result['model_input']['last_recorded_clock']['evidence_id']
    resolved = resolve_player_evidence(result, [clock_id], actor_label='T2')
    assert set(resolved[0]['record']) == {'tick', 'time_remaining'}


def test_receiver_availability_cannot_be_guessed_from_origin_or_promoted_before_receipt():
    data = source(); row = observation('9', 'missing-date'); row['recipients'][0].pop('availability_tick')
    data['information']['observations'] = [row]
    with pytest.raises(ValueError): build(data)


def test_stable_ids_do_not_include_cut_and_bindings_detect_source_mutation():
    data = source(); first = build(data); data['tick'] = 102; second = build(data)
    assert records(first, 'player_state')[0]['evidence_id'] == records(second, 'player_state')[0]['evidence_id']
    first['bindings']['team_context']['model_input']['source']['frame']['players'][0]['health'] = 1
    with pytest.raises(ValueError): restore_player_projection(first)


def test_death_ledger_alone_blocks_action_between_frames():
    data = source(); data['deaths'] = [{'id': 'death', 'victim_id': '7', 'team': 'T',
                                      'tick': 101, 'availability_tick': 101}]
    result = build(data)
    assert result['model_input']['target_life']['can_act'] is False
    with pytest.raises(ValueError): resolve_player_evidence(result, [], actor_label='T2')


def test_discovery_anchor_cannot_predate_its_availability():
    data = source(); data['tick'] = 103
    data['events'] = [{'id': 'shot', 'type': 'weapon_fire', 'actor_id': '7',
                       'tick': 100, 'availability_tick': 103}]
    result = build(data, purpose='discovery'); row = records(result, 'event')[0]
    assert resolve_player_candidates(result, [row['evidence_id']])[0]['cut_tick'] == 103


@pytest.mark.parametrize('field,value', [('recipient_id', 'T1'), ('availability_tick', 102),
                                        ('condition', 'rewritten restriction'), ('kind', 'shots')])
def test_rehashed_individual_wrapper_is_reconstructed_from_admitted_source(field, value):
    from ai_coach.interpretation.replay_coach_evidence import _digest
    result = build()
    result['model_input']['records'][0][field] = value
    result['bindings']['model_input_sha256'] = _digest(result['model_input'])
    with pytest.raises(ValueError, match='individual|source|provenance|causal'):
        restore_player_projection(result)


def test_rehashed_provenance_binding_cannot_legitimize_a_changed_original():
    from ai_coach.interpretation.replay_coach_evidence import _digest
    result = build()
    row = result['model_input']['records'][0]
    row['record']['health'] = 17
    result['bindings']['evidence'][row['evidence_id']]['record_sha256'] = _digest(row['record'])
    result['bindings']['model_input_sha256'] = _digest(result['model_input'])
    with pytest.raises(ValueError, match='individual|source|provenance'):
        restore_player_projection(result)


def witnessed_event(observers, *, kind='player_hurt'):
    witnesses = [{'observer_id': who, 'tick': 100,
                  'source': {'kind': 'go_calculated_contact', 'reference': f'contact-{who}'}}
                 for who in observers]
    return {'id': 'seen-event', 'type': kind, 'tick': 100, 'availability_tick': 100,
            'actor_id': '2', 'actor_team': 'CT', 'victim_id': '7', 'victim_team': 'T',
            'weapon': 'm4a4', 'damage': 21, 'health': 79, 'knowledge': 'calculated_visual_event',
            'observation': deepcopy(witnesses[0]), 'observations': witnesses}


def test_later_own_witness_admits_damage_attacker_without_losing_other_provenance():
    data = source(); data['events'] = [witnessed_event(['9', '7'])]
    result = build(data)
    damage = records(result, 'self_damage')[0]
    assert damage['record']['actor_id'] == 'CT1'
    assert damage['record']['weapon'] == 'm4a4'
    assert [w['observer_id'] for w in damage['record']['observations']] == ['T3', 'T2']
    assert not records(result, 'event')
    assert restore_player_projection(result) == data


def test_all_other_witnesses_remain_conditional_and_are_not_leaked_as_self_damage():
    data = source(); data['events'] = [witnessed_event(['9', '1'])]
    result = build(data)
    damage = records(result, 'self_damage')[0]
    assert not {'actor_id', 'actor_team', 'weapon', 'observation', 'observations'} & damage['record'].keys()
    full = records(result, 'event')[0]
    assert full['access'] == 'team_context_conditional'
    assert [w['observer_id'] for w in full['record']['observations']] == ['T3', 'T1']
    assert restore_player_projection(result) == data


def test_event_with_own_witness_after_another_witness_is_individually_available():
    data = source(); data['events'] = [witnessed_event(['9', '7'], kind='weapon_fire')]
    result = build(data)
    event = records(result, 'event')[0]
    assert event['access'] == 'individual_proxy'
    assert event['record']['observation']['observer_id'] == 'T3'
    assert any(w['observer_id'] == 'T2' for w in event['record']['observations'])
    assert restore_player_projection(result) == data
