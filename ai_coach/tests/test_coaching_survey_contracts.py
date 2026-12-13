"""Decision time, observed execution and global screening are distinct contracts."""
from copy import deepcopy
import importlib

import pytest


def module():
    return importlib.import_module('ai_coach.coaching.survey_contracts')


def units():
    return [{'unit_key': 'cell:p0', 'unit_id': 'cell', 'round': 1,
             'prepared_evidence_ids': ['E1', 'E2', 'E3', 'E4', 'E5']}]


def candidate(cid='C1', decision='E2', start='E1', end='E4'):
    return {'candidate_id': cid, 'round': 1, 'decision_evidence_id': decision,
            'observed_start_evidence_id': start, 'observed_end_evidence_id': end,
            'decision_support_evidence_ids': list(dict.fromkeys(['E1', decision])),
            'execution_observation_evidence_ids': list(dict.fromkeys([start, decision, end])),
            'why_review': 'Compare the actual decision without assuming a mistake.'}


def reading(candidates=None):
    values = [candidate()] if candidates is None else candidates
    return {'dispositions': [{'unit_key': 'cell:p0', 'status': 'candidate' if values else 'no_candidate',
                             'cited_evidence_ids': ['E1', 'E2'], 'limits': ['Partial factual review.']}],
            'candidates': values, 'limits': ['No exhaustive tactical review claimed.']}


@pytest.fixture
def source(monkeypatch):
    contract = module()
    rows = [{'evidence_id': f'n{i}', 'kind': 'player_state' if i != 4 else 'event',
             'access': 'self_state' if i != 4 else 'public_killfeed', 'recipient_id': 'T3',
             'observation_tick': 99+i, 'availability_tick': 99+i, 'record': {}}
            for i in range(1, 6)]
    archive = {'archive_sha256': 'archive-one', 'round': 1, 'start_tick': 100, 'end_tick': 105,
               'cut_tick': 105, 'source_alias': 'fixture', 'participant_ref': 'M9', 'target_label': 'T3',
               'context': {'model_input': {'purpose': 'discovery', 'records': rows}},
               'wire_bindings': {'evidence_aliases': {f'E{i}': f'n{i}' for i in range(1, 6)}}}
    monkeypatch.setattr(contract, 'check_archive', lambda value: value)
    calls = []
    def resolve(context, ids):
        calls.extend(ids)
        result = []
        for eid in ids:
            row = next(row for row in context['model_input']['records'] if row['evidence_id'] == eid)
            if row['access'] not in {'self_state', 'self_action', 'own_utility_tracking'} or row['availability_tick'] >= 103:
                raise ValueError('candidate decision must be own and alive')
            result.append({'cut_tick': row['availability_tick']})
        return result
    monkeypatch.setattr(contract, 'resolve_player_candidates', resolve)
    exposure = {(1, f'E{i}'): 'archive-one' for i in range(1, 6)}
    return contract, archive, lambda number: archive, exposure, calls


def test_survey_decision_cut_does_not_move_to_observed_end_or_death(source):
    contract, _, load, exposure, calls = source
    value = reading()
    original = deepcopy(value)
    proof = contract.validate_screening(value, units(), load, exposure)
    anchor = proof['candidates'][0]
    assert anchor['cut_tick'] == 101
    assert anchor['review_scope'] == {'mode': 'continuation', 'start_tick': 100, 'end_tick': 101}
    assert anchor['observed_window'] == {'start_tick': 100, 'end_tick': 103}
    assert anchor['decision_evidence_id'] == 'E2'
    assert calls == ['n2']  # A death endpoint is observation, not an actionable decision.
    assert 'why_review' not in anchor and 'execution_observation_evidence_ids' not in anchor
    assert value == original


def test_survey_one_tick_window_is_valid_without_minimum_duration(source):
    contract, _, load, exposure, _ = source
    proof = contract.validate_screening(reading([candidate(end='E2')]), units(), load, exposure)
    assert proof['candidates'][0]['observed_window'] == {'start_tick': 100, 'end_tick': 101}


def test_survey_instant_decision_can_have_later_observed_development(source):
    contract, _, load, exposure, _ = source
    proof = contract.validate_screening(reading([candidate(start='E2')]), units(), load, exposure)
    assert proof['candidates'][0]['review_scope'] == {'mode': 'instant', 'start_tick': 101, 'end_tick': 101}
    assert proof['candidates'][0]['observed_window']['end_tick'] == 103


@pytest.mark.parametrize('mutation', ['future_basis', 'observation_past_end', 'unknown', 'foreign_archive',
                                    'not_received', 'after_death', 'outside_window', 'repeat_support'])
def test_survey_rejects_wrong_temporal_or_exposure_support(source, mutation):
    contract, _, load, exposure, _ = source
    value = reading()
    current = value['candidates'][0]
    if mutation == 'future_basis': current['decision_support_evidence_ids'].append('E3')
    if mutation == 'observation_past_end': current['execution_observation_evidence_ids'].append('E5')
    if mutation == 'unknown': current['decision_support_evidence_ids'].append('E99')
    if mutation == 'foreign_archive': exposure[(1, 'E1')] = 'foreign'
    if mutation == 'not_received': exposure.pop((1, 'E4'))
    if mutation == 'after_death': current.update(decision_evidence_id='E4', decision_support_evidence_ids=['E1', 'E4'])
    if mutation == 'outside_window': current['observed_start_evidence_id'] = 'E3'
    if mutation == 'repeat_support': current['decision_support_evidence_ids'].append('E1')
    with pytest.raises(ValueError):
        contract.validate_screening(value, units(), load, exposure)


def test_survey_dispositions_cover_each_part_once_and_cite_its_own_originals(source):
    contract, _, load, exposure, _ = source
    parts = [dict(units()[0], prepared_evidence_ids=['E1', 'E2']),
             dict(units()[0], unit_key='cell:p1', prepared_evidence_ids=['E3', 'E4', 'E5'])]
    value = reading()
    with pytest.raises(ValueError):
        contract.validate_screening(value, parts, load, exposure)
    value['dispositions'].append({'unit_key': 'cell:p1', 'status': 'insufficient', 'cited_evidence_ids': [],
                                  'limits': ['No reliable conclusion from this part.']})
    proof = contract.validate_screening(value, parts, load, exposure)
    assert proof['insufficient_unit_keys'] == ['cell:p1']
    value['dispositions'][1]['cited_evidence_ids'] = ['E2']
    with pytest.raises(ValueError, match='unit'):
        contract.validate_screening(value, parts, load, exposure)


def test_survey_no_candidate_requires_originals_but_insufficient_may_have_none(source):
    contract, _, load, exposure, _ = source
    value = reading([])
    value['dispositions'][0]['cited_evidence_ids'] = []
    with pytest.raises(ValueError):
        contract.validate_screening(value, units(), load, exposure)
    value['dispositions'][0]['status'] = 'insufficient'
    result = contract.validate_screening(value, units(), load, exposure)
    assert result['candidates'] == [] and result['exhaustive_review_verified'] is False


def test_survey_genuinely_empty_cell_can_be_acknowledged_without_inventing_citations():
    from ai_coach.tests.test_coaching_sweep_regressions import _archive, _Store
    from ai_coach.coaching.survey import build_survey_plan
    contract = module()
    archive = _archive(frames=[100, 1400])
    plan = build_survey_plan(_Store([archive]))
    batch = plan['batches'][0]
    value = {'dispositions': [{'unit_key': unit['unit_key'], 'status': 'no_candidate',
              'cited_evidence_ids': unit['prepared_evidence_ids'][:1],
              'limits': ['An empty factual inventory does not prove absence of player knowledge or good play.']}
             for unit in batch['units']], 'candidates': [], 'limits': ['No tactical quality claim.']}
    proof = contract.validate_screening(value, batch['units'], lambda number: archive, batch['prepared_exposure'])
    empty = next(unit for unit in batch['units'] if unit['status'] == 'empty')
    assert any(row['unit_key'] == empty['unit_key'] and row['cited_evidence_ids'] == []
               for row in proof['dispositions'])
    assert proof['insufficient_unit_keys'] == [] and proof['tactical_quality_approved'] is False


def test_survey_forged_empty_cell_cannot_hide_available_originals(source):
    contract, _, load, exposure, _ = source
    empty = {'unit_key': 'empty:p1', 'unit_id': 'empty', 'round': 1, 'from_tick': 100, 'before_tick': 102,
             'prepared_evidence_ids': [], 'records': [], 'status': 'empty',
             'coverage': {'available_records': 0, 'selected_records': 0, 'pending_records': 0}}
    value = {'dispositions': [{'unit_key': 'empty:p1', 'status': 'no_candidate', 'cited_evidence_ids': [],
                              'limits': ['Declared empty.']}], 'candidates': [], 'limits': ['Partial.']}
    with pytest.raises(ValueError):
        contract.validate_screening(value, [empty], load, exposure)


def test_survey_candidate_status_requires_a_real_decision_from_that_unit(source):
    contract, _, load, exposure, _ = source
    value = reading()
    value['dispositions'][0]['status'] = 'no_candidate'
    with pytest.raises(ValueError):
        contract.validate_screening(value, units(), load, exposure)


def test_survey_pool_cap_is_three_per_round_not_three_globally(source):
    contract, archive, _, exposure, _ = source
    second = deepcopy(archive)
    second.update(round=2, archive_sha256='archive-two')
    packets = units() + [dict(units()[0], unit_key='second:p0', unit_id='second', round=2)]
    exposure.update({(2, f'E{i}'): 'archive-two' for i in range(1, 6)})
    value = reading([candidate('C1'), candidate('C2', decision='E3')])
    value['dispositions'][0]['cited_evidence_ids'].append('E3')
    value['candidates'].extend([{**candidate('C3'), 'round': 2}, {**candidate('C4', decision='E3'), 'round': 2}])
    value['dispositions'].append({'unit_key': 'second:p0', 'status': 'candidate',
                                  'cited_evidence_ids': ['E2', 'E3'], 'limits': ['Partial.']})
    proof = contract.validate_screening(value, packets, lambda number: archive if number == 1 else second, exposure)
    assert len(proof['candidates']) == 4
    value['candidates'].extend([candidate('C5'), candidate('C6')])
    with pytest.raises(ValueError):
        contract.validate_screening(value, packets, lambda number: archive if number == 1 else second, exposure)


def test_survey_duplicate_candidate_ids_are_rejected(source):
    contract, _, load, exposure, _ = source
    with pytest.raises(ValueError):
        contract.validate_screening(reading([candidate(), candidate()]), units(), load, exposure)


def test_survey_local_identifier_boundary_leaves_room_for_global_batch_prefix(source):
    contract, _, load, exposure, _ = source
    local = 'C' * 128
    proof = contract.validate_screening(reading([candidate(local)]), units(), load, exposure)
    anchor = {**proof['candidates'][0], 'candidate_id': 'S01/' + local}
    selected = contract.validate_selection({'considered_candidate_ids': [anchor['candidate_id']],
        'selected_ids': [anchor['candidate_id']], 'limits': ['Boundary test.']}, [anchor])
    assert selected['anchors'][0]['candidate_id'] == 'S01/' + local
    with pytest.raises(ValueError):
        contract.validate_screening(reading([candidate('C' * 129)]), units(), load, exposure)


def test_survey_pool_may_hold_multiple_hypotheses_for_one_decision(source):
    contract, _, load, exposure, _ = source
    proof = contract.validate_screening(reading([candidate('C1'), candidate('C2')]), units(), load, exposure)
    assert [row['candidate_id'] for row in proof['candidates']] == ['C1', 'C2']
    assert proof['candidates'][0]['cut_tick'] == proof['candidates'][1]['cut_tick']


def pool():
    return [{'candidate_id': f'b1/C{i}', 'round': i, 'cut_tick': 100+i,
             'decision_evidence_id': 'E2', 'review_scope': {'mode': 'instant', 'start_tick': 100+i, 'end_tick': 100+i},
             'observed_window': {'start_tick': 100+i, 'end_tick': 105+i}} for i in range(1, 6)]


def test_survey_global_selection_considers_pool_beyond_three_and_selects_none_or_later():
    contract = module()
    values = pool()
    result = {'considered_candidate_ids': [row['candidate_id'] for row in values],
              'selected_ids': ['b1/C5'], 'limits': ['Priority is not expert approval.']}
    proof = contract.validate_selection(result, values)
    assert proof['anchors'] == [values[4]]
    result['selected_ids'] = []
    assert contract.validate_selection(result, values)['anchors'] == []


@pytest.mark.parametrize('mutation', ['missing_considered', 'new_id', 'duplicate', 'four_selected', 'repeated_considered'])
def test_survey_global_selection_cannot_ignore_or_invent_pool_members(mutation):
    contract = module()
    values = pool()
    result = {'considered_candidate_ids': [row['candidate_id'] for row in values], 'selected_ids': [], 'limits': ['Partial.']}
    if mutation == 'missing_considered': result['considered_candidate_ids'].pop()
    if mutation == 'new_id': result['selected_ids'] = ['invented']
    if mutation == 'duplicate': result['selected_ids'] = ['b1/C1', 'b1/C1']
    if mutation == 'four_selected': result['selected_ids'] = [row['candidate_id'] for row in values[:4]]
    if mutation == 'repeated_considered': result['considered_candidate_ids'][-1] = result['considered_candidate_ids'][0]
    with pytest.raises(ValueError):
        contract.validate_selection(result, values)


def test_survey_empty_pool_preserves_zero_without_placeholder_candidate():
    contract = module()
    value = {'considered_candidate_ids': [], 'selected_ids': [], 'limits': ['No supported candidates.']}
    assert contract.validate_selection(value, [])['anchors'] == []


@pytest.mark.parametrize('mutation', ['future_scope', 'retrospective_prose', 'reversed_window', 'duplicate_cut'])
def test_survey_selection_requires_neutral_dated_anchors(mutation):
    contract = module()
    values = pool()
    if mutation == 'future_scope': values[0]['review_scope']['end_tick'] += 1
    if mutation == 'retrospective_prose': values[0]['review_scope']['why_review'] = 'Later he died.'
    if mutation == 'reversed_window': values[0]['observed_window']['end_tick'] = 1
    if mutation == 'duplicate_cut': values[1].update({key: deepcopy(values[0][key]) for key in ('round', 'cut_tick', 'review_scope', 'observed_window')})
    value = {'considered_candidate_ids': [row['candidate_id'] for row in values],
             'selected_ids': [row['candidate_id'] for row in values[:2]], 'limits': ['Partial.']}
    with pytest.raises(ValueError):
        contract.validate_selection(value, values)


def test_survey_judgment_instructions_require_feasibility_without_forcing_game_rules():
    contract = module()
    text = contract.JUDGMENT_FEASIBILITY_PROMPT
    assert 'viabilidad' in text and 'contraevidencia' in text
    assert 'daño' in text and 'clutch' in text
    assert '0,25' not in text and 'milisegundos' not in text


def test_survey_actual_factual_archive_admits_decision_before_observed_end():
    contract = module()
    from ai_coach.tests.test_coaching_flow import real_archive
    archive = real_archive(1)
    rows = archive['context']['model_input']['records']
    own = {row['availability_tick']: f'E{i+1}' for i, row in enumerate(rows)
           if row['kind'] == 'player_state' and row['access'] == 'self_state'}
    first, decision, last = own[100], own[101], own[103]
    values = [{'unit_key': 'real:p0', 'unit_id': 'real', 'round': 1, 'prepared_evidence_ids': [first, decision, last]}]
    value = {'dispositions': [{'unit_key': 'real:p0', 'status': 'candidate', 'cited_evidence_ids': [first, decision], 'limits': ['Fixture.']}],
             'candidates': [candidate(start=first, decision=decision, end=last)], 'limits': ['Fixture.']}
    value['candidates'][0]['decision_support_evidence_ids'] = [first, decision]
    proof = contract.validate_screening(value, values, lambda number: archive,
                                       {(1, eid): archive['archive_sha256'] for eid in (first, decision, last)})
    assert proof['candidates'][0]['cut_tick'] == 101 and proof['candidates'][0]['observed_window']['end_tick'] == 103
