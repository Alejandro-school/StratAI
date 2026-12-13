"""Behavioral regressions for bounded factual decision context; no model/network."""
from copy import deepcopy

import pytest

from ai_coach.coaching import context


def row(kind, at_tick, *, access=None, **record):
    return {'evidence_id': f'native-{kind}-{at_tick}-{record.get("subject_id", "")}', 'kind': kind,
            'observation_tick': at_tick, 'availability_tick': at_tick, 'recipient_id': 'T5',
            'access': access or ('self_state' if kind == 'player_state' else 'self_action'),
            'condition': 'Only if communicated' if access == 'communication_conditional' else '',
            'record': {'observation_tick': at_tick, 'availability_tick': at_tick, **record}}


def archive(rows):
    rows = deepcopy(rows)
    for i, value in enumerate(rows):
        value['evidence_id'] = f'native-{i+1}'
    return {'round': 20, 'start_tick': 1000, 'end_tick': 3000, 'cut_tick': 2500,
            'archive_sha256': 'a'*64, 'source_alias': 'different-match', 'participant_ref': 'M28',
            'target_label': 'T5', 'person_bindings': {'T5': 'M28', 'CT2': 'M11'},
            'context': {'model_input': {'purpose': 'judgment', 'side': 'T', 'tick_rate': 64,
                        'target_life': {'can_act': True},
                        'source_policies': {'uncertainty': {'actual_attention': 'unknown'}},
                        'map_reference': {'pos_x': -100, 'pos_y': 200, 'scale': 5}, 'records': rows}},
            'wire_bindings': {'reference_aliases': {'R1': 'native-source'},
                              'evidence_aliases': {f'E{i+1}': r['evidence_id'] for i, r in enumerate(rows)}}}


def scope(**changes):
    return {'start_tick': 2000, 'end_tick': 2500, 'mode': 'continuation', **changes}


@pytest.fixture(autouse=True)
def admitted_fixture(monkeypatch):
    # Production always calls check_archive. Real archives are covered by the
    # separate source-backed QA; synthetic tests isolate selection and budgets.
    monkeypatch.setattr(context, 'check_archive', lambda value: value)


def test_dense_states_and_duplicate_events_do_not_displace_factual_families():
    rows = [row('player_state', tick, steam_id='T5', health=100, payload='s'*100)
            for tick in range(1800, 2501)]
    for tick in range(2100, 2400, 50):
        record = {'actor_id': 'T5', 'type': 'weapon_fire', 'id': 'native-source',
                  'source': {'kind': 'demo_atomic_event', 'reference': 'native-source'}, 'tick': tick}
        rows.extend([row('event', tick, **record), row('shots', tick, **{**record, 'id': f'action-{tick}'})])
    rows.extend([
        row('self_damage', 2330, access='self_state', damage=11),
        row('self_damage', 2390, access='self_state', damage=12),
        row('round_context', 2500, access='public_or_objective_proxy', phase='preplant'),
        row('information_observation', 2498, access='individual_proxy', subject_id='CT2', observer_id='T5'),
        row('sound_information_observation', 2499, access='individual_proxy', subject_id='contact-b', observer_id='T5'),
        row('utility_information_observation', 2497, access='communication_conditional', object_id='smoke-1', observer_id='T2'),
        row('projectiles', 2490, access='own_utility_tracking', projectile_id='grenade-1', visible=False),
    ])
    result = context.build_decision_context(archive(rows), scope())
    kinds = {r['kind'] for r in result['records']}
    assert {'player_state', 'shots', 'self_damage', 'round_context', 'information_observation',
            'sound_information_observation', 'utility_information_observation', 'projectiles'} <= kinds
    assert len([r for r in result['records'] if r['kind'] == 'shots']) == 6
    assert len([r for r in result['records'] if r['kind'] == 'self_damage']) == 2
    assert not any(r['kind'] == 'event' for r in result['records'])
    assert len(context.canonical(result)) <= 32768
    assert result['coverage']['pending_records'] > 0


def test_keeps_start_state_latest_state_current_objective_and_source_aliases():
    source = archive([
        row('player_state', 1500, steam_id='T5', health=100),
        row('player_state', 1999, steam_id='T5', health=95),
        row('player_state', 2200, steam_id='T5', health=90),
        row('player_state', 2499, steam_id='T5', health=85, source={'reference': 'native-source'}),
        row('round_context', 1500, access='public_or_objective_proxy', phase='freeze'),
        row('round_context', 2499, access='public_or_objective_proxy', phase='preplant'),
    ])
    result = context.build_decision_context(source, scope())
    assert {'E2', 'E4', 'E6'} <= set(result['prepared_evidence_ids'])
    assert result['records'][result['prepared_evidence_ids'].index('E4')]['record']['source'] == {'reference': 'R1'}
    assert result['round'] == 20 and result['participant_ref'] == 'M28' and result['target_label'] == 'T5'
    assert result['archive_ref'] == source['archive_sha256']
    assert result['source_policies'] == source['context']['model_input']['source_policies']


def test_latest_per_contact_observer_and_access_retains_conditional_and_offscreen_knowledge():
    rows = [row('information_observation', tick, access='individual_proxy', subject_id='CT2', observer_id='T5')
            for tick in range(1000, 2499, 5)]
    rows.extend([
        row('information_observation', 2499, access='individual_proxy', subject_id='CT2', observer_id='T5'),
        row('information_observation', 2400, access='individual_proxy', subject_id='CT4', observer_id='T5'),
        row('information_observation', 2490, access='communication_conditional', subject_id='CT2', observer_id='T2'),
        row('projectiles', 1500, access='own_utility_tracking', projectile_id='own-active', visible=False),
    ])
    result = context.build_decision_context(archive(rows), scope())
    expected = {f'E{i}' for i in range(len(rows)-3, len(rows)+1)}
    assert expected <= set(result['prepared_evidence_ids'])
    communication = next(r for r in result['records'] if r['access'] == 'communication_conditional')
    assert communication['condition'] == 'Only if communicated'
    offscreen = next(r for r in result['records'] if r['kind'] == 'projectiles')
    assert offscreen['record']['visible'] is False and offscreen['availability_tick'] < scope()['start_tick']


def test_no_record_field_is_truncated_and_builder_does_not_mutate_archive():
    source = archive([row('shots', 2200, actor_id='T5', payload='á'*1000,
                          literal={'nil': None, 'false': False, 'zero': 0, 'empty': [], 'nested': {'a': [1, 2]}})])
    before = deepcopy(source)
    result = context.build_decision_context(source, scope())
    expected = deepcopy(source['context']['model_input']['records'][0])
    expected['evidence_id'] = 'E1'
    assert result['records'] == [expected]
    assert source == before
    assert result['prepared_evidence_ids'] == ['E1']
    assert result['exposure_status'] == 'prepared_not_confirmed'


def test_huge_individual_is_explicitly_pending_and_does_not_block_other_families():
    source = archive([row('information_observation', 2500, access='individual_proxy', subject_id='CT2', payload='x'*50000),
                      row('shots', 2200, actor_id='T5'), row('self_damage', 2300, access='self_state', damage=9)])
    result = context.build_decision_context(source, scope())
    assert {'E2', 'E3'} <= set(result['prepared_evidence_ids']) and 'E1' not in result['prepared_evidence_ids']
    assert result['coverage']['oversized_record_count'] == 1
    assert 'E1' in result['coverage']['oversized_evidence_ids_sample']
    assert result['coverage']['pending_records'] == 1
    assert len(context.canonical(result)) <= 32768


def test_metadata_overflow_returns_deferred_without_claiming_original_exposure():
    source = archive([row('shots', 2200)])
    source['context']['model_input']['source_policies']['large'] = 'p'*40000
    result = context.build_decision_context(source, scope())
    assert result['status'] == 'deferred' and result['deferred_reason'] == 'metadata_exceeds_budget'
    assert result['records'] == result['prepared_evidence_ids'] == []
    assert result['metadata_omitted'] is True and result['required_bytes'] > 32768
    assert result['coverage']['pending_records'] == 1
    assert result['exposure_status'] == 'prepared_not_confirmed'
    assert len(context.canonical(result)) <= 32768


def test_small_budget_complete_records_and_exact_pending_accounting():
    source = archive([row('shots', 2000+i, actor_id='T5', payload='v'*1200) for i in range(25)])
    result = context.build_decision_context(source, scope(), max_bytes=8192)
    assert 0 < len(result['records']) < 25
    assert len(context.canonical(result)) <= 8192
    assert all(r['record']['payload'] == 'v'*1200 for r in result['records'])
    coverage = result['coverage']
    assert coverage['available_records'] == 25 == coverage['selected_records']+coverage['pending_records']
    assert coverage['pending_candidates'] > 0
    assert all(f['available'] == f['selected']+f['pending'] for f in coverage['families'].values())


def test_chronological_output_with_stable_same_tick_source_order():
    source = archive([row('self_damage', 2400, access='self_state', damage=9),
                      row('shots', 2100), row('player_state', 2400, steam_id='T5'), row('shots', 2300)])
    result = context.build_decision_context(source, scope())
    keys = [(r['availability_tick'], r['observation_tick'], int(r['evidence_id'][1:])) for r in result['records']]
    assert keys == sorted(keys)
    assert context.canonical(result) == context.canonical(context.build_decision_context(source, scope()))


@pytest.mark.parametrize('change', [{'start_tick': 999}, {'end_tick': 2501}, {'end_tick': 1999},
                                     {'mode': 'mystery'}, {'start_tick': True}, {'start_tick': 2501},
                                     {'start_tick': 2500}])
def test_invalid_scope_is_rejected(change):
    with pytest.raises(ValueError):
        context.build_decision_context(archive([]), scope(**change))


@pytest.mark.parametrize('change', ['future', 'wrong_recipient', 'hidden', 'availability_before_observation', 'discovery'])
def test_inadmissible_source_is_not_silently_counted_or_exposed(change):
    source = archive([row('shots', 2200)])
    value = source['context']['model_input']['records'][0]
    if change == 'future':
        value['availability_tick'] = 2600
    elif change == 'wrong_recipient':
        value['recipient_id'] = 'T2'
    elif change == 'hidden':
        value['access'] = 'omniscient_enemy_state'
    elif change == 'availability_before_observation':
        value['availability_tick'] = 2100
    else:
        source['context']['model_input']['purpose'] = 'discovery'
    with pytest.raises(ValueError):
        context.build_decision_context(source, scope())


def test_archive_validator_is_called_and_failure_propagates(monkeypatch):
    def fail(_):
        raise ValueError('archive integrity differs')
    monkeypatch.setattr(context, 'check_archive', fail)
    with pytest.raises(ValueError, match='integrity'):
        context.build_decision_context(archive([]), scope())


@pytest.mark.parametrize('budget', [True, 0, 1023, 32769, 65536])
def test_budget_does_not_silently_expand(budget):
    with pytest.raises(ValueError):
        context.build_decision_context(archive([]), scope(), max_bytes=budget)


def test_another_players_public_death_is_not_classified_as_received_damage():
    source = archive([row('death_context', 2400, access='public_killfeed', victim_id='CT2', actor_id='T1')])
    result = context.build_decision_context(source, scope())
    assert 'received_damage' not in result['coverage']['families']
    assert result['coverage']['families']['public_events']['selected'] == 1


def test_conditional_death_context_remains_conditional_team_information():
    source = archive([row('death_context', 2400, access='team_context_conditional', victim_id='T2')])
    source['context']['model_input']['records'][0]['condition'] = 'Only if team information was communicated'
    result = context.build_decision_context(source, scope())
    assert 'public_events' not in result['coverage']['families']
    assert result['coverage']['families']['team_state']['selected'] == 1
    assert result['records'][0]['condition'] == 'Only if team information was communicated'


@pytest.mark.parametrize('can_act', [False, None, 1])
def test_judgment_requires_confirmed_ability_to_act(can_act):
    source = archive([row('player_state', 2500, steam_id='T5', alive=False)])
    source['context']['model_input']['target_life']['can_act'] = can_act
    with pytest.raises(ValueError, match='act|judgment'):
        context.build_decision_context(source, scope())


def test_deferred_status_metadata_itself_is_accounted_at_exact_budget_edge():
    source = archive([row('shots', 2300, payload='x'*50000)])
    normal = context.build_decision_context(source, scope())
    limit = len(context.canonical(normal))-1
    result = context.build_decision_context(source, scope(), max_bytes=limit)
    assert len(context.canonical(result)) <= limit
    assert result['status'] == 'deferred' and result['records'] == []


def test_review_window_can_end_before_current_decision_without_rewriting_its_dates():
    source = archive([row('player_state', 2000, steam_id='T5', health=100),
                      row('shots', 2200), row('self_damage', 2400, damage=11),
                      row('player_state', 2500, steam_id='T5', health=89)])
    window = scope(end_tick=2300)
    result = context.build_decision_context(source, window)
    assert result['review_scope'] == window and result['cut_tick'] == 2500
    assert result['selection_horizon'] == {'from_tick': 2000, 'through_tick': 2500}
    assert {r['availability_tick'] for r in result['records']} == {2000, 2200, 2400, 2500}
    assert 'model_received_ids' not in result


def test_judgment_payload_carries_neutral_focus_and_only_prepared_originals(monkeypatch):
    source = archive([row('player_state', 2000, steam_id='T5', health=100), row('shots', 2500)])
    monkeypatch.setattr(context, 'build_overview', lambda a: {'cut_tick': a['cut_tick'], 'partial': True})
    window = scope(end_tick=2400)
    payload, exposure = context.judgment_input(source, window)
    assert payload['review_scope'] == window
    assert '2400' in payload['review_question'] and '2500' in payload['review_question']
    assert 'why_review' not in payload and 'seed_originals' not in payload
    assert exposure == {(20, r['evidence_id']): source['archive_sha256']
                        for r in payload['decision_context']['records']}
    assert payload['decision_context']['exposure_status'] == 'prepared_not_confirmed'


def test_review_question_rejects_future_window_and_selection_prose():
    with pytest.raises(ValueError):
        context.review_question(scope(end_tick=2600), 2500)
    with pytest.raises(ValueError):
        context.review_question({**scope(), 'why_review': 'expected answer'}, 2500)
