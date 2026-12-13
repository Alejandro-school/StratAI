from copy import deepcopy

import pytest

from ai_coach.interpretation.replay_coach_evidence import (
    build_coach_evidence, restore_projection, resolve_evidence_ids,
)


def roster():
    sides = {1: 'T', 2: 'CT', 3: 'CT', 4: 'CT', 5: 'CT', 6: 'T', 7: 'T', 8: 'CT', 9: 'T', 10: 'T'}
    return [{'player_id': str(i), 'team': sides[i], 'name': f'P{i:02}'} for i in sides]


def projection():
    own = [{'steam_id': '1', 'name': 'P01', 'team': 'T', 'alive': False, 'health': 0},
           {'steam_id': '9', 'name': 'P09', 'team': 'T', 'alive': True, 'health': 90}]
    death = {'id': 'kill-1', 'tick': 98, 'availability_tick': 98, 'victim_id': '4', 'name': 'P04', 'team': 'CT'}
    frame = {'tick': 100, 'players': own, 'bomb': {'state': 'dropped', 'observation_tick': 100, 'availability_tick': 100},
             'death_markers': [death]}
    return {'schema_id': 'stratai.team_replay_projection@13', 'round': 3, 'side': 'T', 'tick': 100,
        'availability_tick': 100, 'frame': frame, 'frames': [deepcopy(frame)],
        'information': {'observations': [], 'contacts': [], 'round_start_tick': 0},
        'sound_information': {'observations': [], 'communication_model': 'possible_not_confirmed'},
        'utility_information': {'observations': []}, 'events': [{'type': 'kill', 'tick': 98,
            'availability_tick': 98, 'killer_id': '9', 'killer_name': 'P09', 'victim_id': '4', 'victim_name': 'P04'}],
        'deaths': [deepcopy(death)], 'unknown_death_positions': [], 'uncertainty': {}}


def context(source=None, **kwargs):
    return build_coach_evidence(source or projection(), roster(), source_alias='C004', **kwargs)


def test_participant_names_are_resolved_before_model_consumption():
    data = context()['model_input']['source']
    assert data['frame']['players'][1]['steam_id'] == 'T4'
    assert data['frame']['players'][1]['name'] == 'T4'
    assert data['frame']['death_markers'][0]['victim_id'] == 'CT3'
    assert data['frame']['death_markers'][0]['name'] == 'CT3'
    assert data['events'][0]['killer_id'] == data['events'][0]['killer_name'] == 'T4'
    assert data['events'][0]['victim_id'] == data['events'][0]['victim_name'] == 'CT3'


def test_projection_and_all_native_values_can_be_restored_without_mutation():
    source = projection(); before = deepcopy(source)
    result = context(source)
    assert source == before and restore_projection(result) == before


def test_sound_contacts_and_region_object_ids_never_become_CT_names():
    source = projection()
    source['sound_information']['observations'] = [{'id': 'sound-1', 'observer_id': '9', 'observation_tick': 99,
        'availability_tick': 99, 'source_side': 'CT', 'emitter_location': {'status': 'located',
        'contact_id': 'audible-contact:4', 'position': {'x': 10, 'y': 20}},
        'region': {'candidates': [{'id': '4', 'label': 'Place'}]}, 'object_id': '4'}]
    data = context(source)['model_input']['source']['sound_information']['observations'][0]
    assert data['observer_id'] == 'T4' and data['emitter_location']['contact_id'] == 'audible-contact:4'
    assert data['region']['candidates'][0]['id'] == data['object_id'] == '4'


def test_participant_lists_and_pseudonym_ids_share_the_same_mapping():
    source = projection()
    source['frame']['bomb']['affected_player_ids'] = ['P01', 'P04']
    source['frame']['bomb']['present_player_ids'] = ['1', '4']
    data = context(source)['model_input']['source']['frame']['bomb']
    assert data['affected_player_ids'] == data['present_player_ids'] == ['T1', 'CT3']


def test_defuser_identity_uses_the_same_participant_domain_on_CT_side():
    source = projection(); source['side'] = 'CT'
    source['frame']['players'] = [{'steam_id': '4', 'name': 'P04', 'team': 'CT', 'alive': True}]
    source['frame']['bomb'].update(state='planted', defuser_id='4', carrier_id=None)
    result = context(source)
    assert result['model_input']['source']['frame']['bomb']['defuser_id'] == 'CT3'
    assert restore_projection(result) == source


def test_code_resolves_existing_ids_instead_of_accepting_model_written_paths():
    result = context(); marker = result['model_input']['source']['frame']['death_markers'][0]
    selected = resolve_evidence_ids(result, [marker['_evidence_id']], actor_labels=['T4'])
    assert selected[0]['record']['victim_id'] == 'CT3'
    assert selected[0]['source_pointer'] == '/frame/death_markers/0'
    with pytest.raises(ValueError): resolve_evidence_ids(result, ['/source/contacts/0'])
    with pytest.raises(ValueError): resolve_evidence_ids(result, ['not-present'])


def test_dead_or_other_side_actors_are_not_accepted_as_action_recipients():
    result = context(); eid = result['model_input']['source']['frame']['bomb']['_evidence_id']
    for actors in [['T1'], ['CT3'], ['4']]:
        with pytest.raises(ValueError): resolve_evidence_ids(result, [eid], actor_labels=actors)


def test_reference_validation_does_not_silently_accept_tampered_facts():
    result = context(); marker = result['model_input']['source']['frame']['death_markers'][0]
    eid = marker['_evidence_id']; marker['victim_id'] = 'CT4'
    with pytest.raises(ValueError): resolve_evidence_ids(result, [eid])


@pytest.mark.parametrize('kind', ['observation', 'availability', 'frame'])
def test_future_input_is_rejected(kind):
    source = projection()
    if kind == 'observation': source['frame']['bomb']['observation_tick'] = 101
    if kind == 'availability': source['frame']['bomb']['availability_tick'] = 101
    if kind == 'frame': source['frames'][0]['tick'] = 101
    with pytest.raises(ValueError): context(source)


def test_ambiguous_roster_and_unknown_participant_do_not_generate_guessed_labels():
    people = roster(); people.append(deepcopy(people[0]))
    with pytest.raises(ValueError): build_coach_evidence(projection(), people, source_alias='C004')
    source = projection(); source['frame']['players'][0]['steam_id'] = '99'
    with pytest.raises(ValueError): context(source)


def test_contradictory_source_names_are_rejected_instead_of_silently_corrected():
    source = projection(); source['deaths'][0]['name'] = 'P05'
    with pytest.raises(ValueError): context(source)


def test_last_seen_names_and_dates_do_not_become_current_enemy_positions():
    source = projection()
    source['information']['contacts'] = [{'subject_id': '5', 'name': 'P05', 'subject_side': 'CT',
        'observation_tick': 96, 'availability_tick': 96, 'state': 'last_observed',
        'current_position_status': 'unknown', 'position': {'x': 7, 'y': 8}}]
    row = context(source)['model_input']['current_and_recent']['visual_contacts'][0]
    assert row['record']['name'] == row['record']['subject_id'] == 'CT4'
    assert row['age_seconds'] == 4 / 64 and row['record']['current_position_status'] == 'unknown'


def test_recent_sounds_keep_location_witnesses_and_uncertainty_without_counting_enemies():
    source = projection()
    def sound(oid, observer, tick, contact='audible-contact:4'):
        return {'id': oid, 'observer_id': observer, 'observation_tick': tick, 'availability_tick': tick,
            'source_side': 'CT', 'side_status': 'native_origin_estimate_not_recognition',
            'status': 'estimated_possible_reception', 'recipients': [{'player_id': '9', 'reception': 'possible'}],
            'emitter_location': {'status': 'located', 'contact_id': contact, 'position': {'x': tick, 'y': 20}}}
    source['sound_information']['observations'] = [sound('old', '9', 1), sound('a', '9', 98),
        sound('b', '7', 98), sound('older-contact', '9', 2, 'audible-contact:5')]
    result = context(source, tick_rate=10, recent_seconds=5)
    recent = result['model_input']['current_and_recent']
    assert len(recent['located_sounds']) == 1
    group = recent['located_sounds'][0]
    assert group['contact_id'] == 'audible-contact:4' and group['observer_labels'] == ['T3', 'T4']
    assert group['age_seconds'] == 0.2 and group['current_position_status'] == 'unknown'
    assert len(group['observations']) == 2 and group['observations'][0]['record']['recipients'][0]['reception'] == 'possible'
    assert recent['alive_counts']['counts'] is None
    assert len(result['model_input']['source']['sound_information']['observations']) == 4
    assert restore_projection(result) == source


def test_counts_require_explicit_complete_public_ledger_and_deduplicate_victims():
    source = projection()
    assert context(source)['model_input']['current_and_recent']['alive_counts']['counts'] is None
    # Complete ledger must agree with the own-side dead snapshot as well.
    with pytest.raises(ValueError): context(source, public_deaths_complete=True)
    own_death = {'id': 'own-kill', 'tick': 90, 'availability_tick': 90, 'victim_id': '1', 'team': 'T'}
    source['deaths'].extend([deepcopy(source['deaths'][0]), own_death])
    current = context(source, public_deaths_complete=True)['model_input']['current_and_recent']
    assert current['alive_counts']['counts'] == {'T': 4, 'CT': 4}
    assert len(current['alive_counts']['evidence_ids']) >= 2


def test_recent_events_retain_all_old_history_and_clock_does_not_extrapolate():
    source = projection(); source['events'].append({'id': 'old', 'tick': 1, 'type': 'weapon_fire', 'actor_id': '9'})
    source['frames'][0]['tick'] = 96; source['frames'][0]['time_remaining'] = 69.19
    source['frame']['round_context'] = {'clock_status': 'unavailable', 'clock_reason': 'sample_not_current',
        'observation_tick': 96, 'availability_tick': 96, 'round_remaining_seconds': None}
    result = context(source, tick_rate=10, recent_seconds=5); recent = result['model_input']['current_and_recent']
    assert len(recent['events']) == 1 and len(result['model_input']['source']['events']) == 2
    assert recent['clock']['round_remaining_seconds'] is None
    assert recent['last_recorded_clock']['value_seconds'] == 69.19
    assert recent['last_recorded_clock']['age_seconds'] == 0.4
    assert recent['last_recorded_clock']['status'] == 'historical_display_value_not_current_exact_clock'


@pytest.mark.parametrize('target', ['summary', 'participants', 'map'])
def test_integrity_covers_summary_roster_and_map_not_only_reversible_source(target):
    result = context(map_reference={'map': 'Mirage'})
    if target == 'summary': result['model_input']['current_and_recent']['players'][1]['health'] = 1
    if target == 'participants': result['model_input']['participants'][0]['label'] = 'CT4'
    if target == 'map': result['model_input']['map_reference']['map'] = 'Elsewhere'
    with pytest.raises(ValueError): resolve_evidence_ids(result, [])


def test_unchanged_record_evidence_ids_remain_stable_at_later_cut():
    source = projection(); later = deepcopy(source); later['tick'] = later['frame']['tick'] = 104
    first = context(source)['model_input']['source']['deaths'][0]['_evidence_id']
    second = context(later)['model_input']['source']['deaths'][0]['_evidence_id']
    assert first == second


def test_complete_history_projection_requires_explicit_versioned_policy():
    source=projection();source['schema_id']='stratai.team_replay_projection@14'
    with pytest.raises(ValueError):context(source)
    source['history_policy']='all_admitted_observations'
    result=context(source)
    assert restore_projection(result)==source
    assert result['model_input']['source']['history_policy']=='all_admitted_observations'
