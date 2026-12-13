"""Deterministic factual survey and transport boundaries; no model calls."""
from copy import deepcopy

import pytest

from ai_coach.coaching import survey
from ai_coach.interpretation import replay_player_overview
from ai_coach.interpretation.replay_player_transport import canonical
from ai_coach.tests.test_coaching_context import archive, row


def source(monkeypatch, records, *, number=1, start=1000, end=3000):
    monkeypatch.setattr(survey, 'check_archive', lambda value: value)
    monkeypatch.setattr(replay_player_overview, 'check_archive', lambda value: value)
    value = archive(records)
    value.update(round=number, start_tick=start, end_tick=end, cut_tick=end,
                 source_sha256='b'*64, archive_sha256=f'{number:064x}')
    value['context']['model_input']['purpose'] = 'discovery'
    return value


class Store:
    def __init__(self, archives):
        self.archives = {value['round']: value for value in archives}
        self.round_numbers = tuple(self.archives)
        self.source_alias = archives[0]['source_alias']
        self.participant_ref = archives[0]['participant_ref']
    def load(self, number):
        return self.archives[number]


def all_records(packet):
    return [value for unit in packet['units'] for value in unit['records']]


def test_all_cells_including_empty_and_no_action_cells_are_preserved(monkeypatch):
    active = source(monkeypatch, [row('player_state', 1000, steam_id='T5'),
                                  row('player_state', 3000, steam_id='T5')])
    packet = survey.build_survey(active)
    assert [(u['from_tick'], u['before_tick']) for u in packet['units']] == [
        (1000, 1640), (1640, 2280), (2280, 2920), (2920, 3001)]
    assert [u['unit_id'] for u in packet['units']] == ['r1:1000:1640', 'r1:1640:2280', 'r1:2280:2920', 'r1:2920:3001']
    assert packet['units'][1]['status'] == 'empty'
    assert packet['units'][1]['coverage']['available_records'] == 0
    assert len(all_records(packet)) == 2
    assert packet['metadata']['bin_seconds'] == 10
    assert packet['metadata']['temporal_bins_are_not_tactical_windows'] is True
    assert packet['metadata']['survey_from_tick'] == 1000
    assert packet['metadata']['survey_before_tick'] == 3001


def test_keeps_all_actions_and_damage_despite_dense_states_without_renumbering(monkeypatch):
    rows = [row('player_state', tick, steam_id='T5') for tick in range(1000, 1200)]
    rows += [row('shots', 1100+i, actor_id='T5', sequence=i) for i in range(25)]
    rows += [row('self_damage', 1111, access='self_state', damage=9)]
    active = source(monkeypatch, rows)
    packet = survey.build_survey(active)
    ids = {r['evidence_id'] for r in all_records(packet)}
    assert {f'E{i+1}' for i in range(200, 226)} <= ids
    assert {'E1', 'E200'} <= ids and 'E100' not in ids
    coverage = packet['units'][0]['coverage']['families']
    assert coverage['own_actions']['pending'] == coverage['received_damage']['pending'] == 0
    assert coverage['own_state']['pending'] == 198


def test_boundary_ticks_belong_to_exactly_one_unit_and_source_order_is_not_time(monkeypatch):
    active = source(monkeypatch, [row('shots', 1640), row('shots', 1639), row('shots', 3000)])
    units = survey.build_survey(active)['units']
    assert units[0]['prepared_evidence_ids'] == ['E2']
    assert units[1]['prepared_evidence_ids'] == ['E1']
    assert units[-1]['prepared_evidence_ids'] == ['E3']
    assert sum(len(u['prepared_evidence_ids']) for u in units) == 3


def test_information_boundaries_keep_observer_access_condition_and_offscreen_utility(monkeypatch):
    rows = [row('information_observation', t, access='individual_proxy', subject_id='CT2', observer_id='T5')
            for t in (1001, 1002, 1003)]
    rows += [row('information_observation', 1002, access='communication_conditional', subject_id='CT2', observer_id='T2'),
             row('projectiles', 1004, access='own_utility_tracking', projectile_id='own', visible=False),
             row('round_context', 1000, access='public_or_objective_proxy', phase='preplant'),
             row('round_context', 1600, access='public_or_objective_proxy', phase='postplant')]
    records = all_records(survey.build_survey(source(monkeypatch, rows)))
    assert {r['evidence_id'] for r in records} == {'E1', 'E3', 'E4', 'E5', 'E6', 'E7'}
    assert next(r for r in records if r['evidence_id'] == 'E4')['condition'] == 'Only if communicated'
    assert next(r for r in records if r['evidence_id'] == 'E5')['record']['visible'] is False


def test_restore_is_exact_and_mutation_or_foreign_aliases_fail(monkeypatch):
    active = source(monkeypatch, [row('shots', 1050, source={'reference': 'native-source'},
                                     value={'null': None, 'false': False, 'zero': 0, 'empty': []})])
    before = canonical(active)
    packet = survey.build_survey(active)
    assert packet['units'][0]['records'][0]['record']['source']['reference'] == 'R1'
    assert survey.restore_survey_records(packet, active) == active['context']['model_input']['records']
    assert canonical(active) == before
    damaged = deepcopy(packet)
    damaged['units'][0]['records'][0]['record']['value']['zero'] = False
    with pytest.raises(ValueError):
        survey.restore_survey_records(damaged, active)


def test_large_aggregate_is_only_deferred_when_its_family_has_selected_observations(monkeypatch):
    rows = [row('utility_information_objects', 1500, access='individual_proxy', object_id='one', history='x'*40000),
             row('utility_information_observation', 1499, access='individual_proxy', object_id='one')]
    packet = survey.build_survey(source(monkeypatch, rows))
    assert [r['evidence_id'] for r in all_records(packet)] == ['E2']
    family = packet['units'][0]['coverage']['families']['utility_information']
    assert family['pending'] == 1
    assert family['omission_reasons']['aggregate_deferred_to_observations'] == 1
    alone = survey.build_survey(source(monkeypatch, rows[:1]))
    assert all_records(alone)[0]['record']['history'] == 'x'*40000


def test_plan_keeps_max_four_rounds_and_chronology_with_local_exposure(monkeypatch):
    archives = [source(monkeypatch, [row('shots', 1000+n*3000)], number=n,
                       start=1000+n*3000, end=1100+n*3000) for n in range(1, 7)]
    plan = survey.build_survey_plan(Store(archives))
    assert plan['status'] == 'prepared'
    assert [batch['round_numbers'] for batch in plan['batches']] == [[1, 2, 3, 4], [5, 6]]
    for batch in plan['batches']:
        assert batch['units'] == batch['payload']['units']
        assert batch['payload_bytes'] == len(canonical(batch['payload'])) <= 524288
        assert set(batch['prepared_exposure']) == {(n, 'E1') for n in batch['round_numbers']}
        assert all(unit['unit_key'] == unit['unit_id'] + ':p1' for unit in batch['units'])
    assert len(plan['unit_ids']) == 6


def test_oversized_cell_is_split_without_truncating_or_losing_actions(monkeypatch):
    active = source(monkeypatch, [row('shots', 1001+i, payload='x'*2300, sequence=i) for i in range(12)], end=1200)
    plan = survey.build_survey_plan(Store([active]), max_batch_bytes=9000)
    assert plan['status'] == 'prepared' and len(plan['batches']) > 1
    parts = [unit for batch in plan['batches'] for unit in batch['units']]
    assert {u['unit_id'] for u in parts} == {'r1:1000:1201'}
    assert [u['part_index'] for u in parts] == list(range(1, len(parts)+1))
    assert all(u['part_count'] == len(parts) for u in parts)
    records = [r for u in parts for r in u['records']]
    assert [r['evidence_id'] for r in records] == [f'E{i}' for i in range(1, 13)]
    assert all(r['record']['payload'] == 'x'*2300 for r in records)
    assert all(len(canonical(batch['payload'])) <= 9000 for batch in plan['batches'])


def test_single_huge_mandatory_original_blocks_instead_of_fake_exposure(monkeypatch):
    active = source(monkeypatch, [row('shots', 1100, payload='x'*20000)], end=1200)
    plan = survey.build_survey_plan(Store([active]), max_batch_bytes=9000)
    assert plan['status'] == 'blocked'
    assert plan['unit_ids'] == ['r1:1000:1201']
    assert plan['blocked_units'][0]['reason'] == 'single_original_exceeds_batch_cap'
    assert not any((1, 'E1') in batch['prepared_exposure'] for batch in plan['batches'])


@pytest.mark.parametrize('change', ['future', 'wrong_recipient', 'hidden', 'judgment'])
def test_invalid_source_is_rejected_not_silently_omitted(monkeypatch, change):
    active = source(monkeypatch, [row('shots', 1100)])
    record = active['context']['model_input']['records'][0]
    if change == 'future': record['availability_tick'] = 3001
    if change == 'wrong_recipient': record['recipient_id'] = 'T1'
    if change == 'hidden': record['access'] = 'omniscient'
    if change == 'judgment': active['context']['model_input']['purpose'] = 'judgment'
    with pytest.raises(ValueError): survey.build_survey(active)


def test_real_source_archive_restores_every_selected_field():
    from ai_coach.tests.test_replay_player_match import archived
    active = archived(1, 100)
    packet = survey.build_survey(active)
    restored = survey.restore_survey_records(packet, active)
    rows = active['context']['model_input']['records']
    ids = [r['evidence_id'] for r in all_records(packet)]
    assert restored == [rows[int(eid[1:])-1] for eid in ids]
    assert sum(u['coverage']['available_records'] for u in packet['units']) == len(rows)
