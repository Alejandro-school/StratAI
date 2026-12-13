"""Independent table rows preserve complete originals and batch isolation."""
from copy import deepcopy
import pytest

from ai_coach.coaching.survey_transport import pack_survey, restore_survey
from ai_coach.interpretation.replay_player_transport import canonical


def payload():
    rows = [{'evidence_id': f'E{n}', 'kind': 'sample', 'access': 'self_state',
             'observation_tick': n, 'availability_tick': n,
             'record': {'steam_id': f'P{n}', 'reference': 'R17',
                        'literal': ['E1', 'R1'], 'values': [None, False, 0, {}, []],
                        'value': v, 'condition': {'reception': 'conditional'}}}
            for n, v in [(9, False), (12, 0), (20, None)]]
    units = [{'round': 1, 'unit_key': 'r1:p1', 'prepared_evidence_ids': ['E9', 'E12', 'E20'],
              'records': rows},
             {'round': 2, 'unit_key': 'r2:p1', 'prepared_evidence_ids': ['E9'],
              'records': [deepcopy(rows[0])]}]
    return {'schema_id': 'stratai.player_survey_batch@1', 'units': units,
            'round_metadata': [{'round': 1}, {'round': 2}], 'literal': {'id': 'E9'}}


def test_tables_preserve_global_aliases_types_and_full_fields_without_mutation():
    original = payload()
    frozen = canonical(original)
    wire = pack_survey(original)
    assert canonical(restore_survey(wire)) == frozen == canonical(original)
    assert wire['encoding'] == 'stratai.survey_original_tables@2'
    assert len(wire['tables']) == 2  # identity remains in each row, not a header per entity
    assert 'P9' in str(wire) and 'E20' in str(wire) and 'R17' in str(wire)


def test_each_packet_and_row_can_be_decoded_without_previous_packets():
    original = payload()
    one = {**original, 'units': original['units'][:1]}
    two = {**original, 'units': original['units'][1:]}
    for value in [one, two, one]:
        assert canonical(restore_survey(pack_survey(value))) == canonical(value)


@pytest.mark.parametrize('change', ['missing', 'duplicate', 'unknown_field', 'short_row', 'tamper'])
def test_corrupt_original_tables_are_rejected(change):
    wire = pack_survey(payload())
    table = wire['tables'][0]
    if change == 'missing': table['rows'].pop()
    if change == 'duplicate': table['rows'].append(deepcopy(table['rows'][0]))
    if change == 'unknown_field': table['columns'].append('unknown')
    if change == 'short_row': table['rows'][0].pop()
    if change == 'tamper': table['rows'][0][0] = 'E99'
    with pytest.raises(ValueError):
        restore_survey(wire)


def test_extra_or_renumbered_prepared_originals_cannot_be_published():
    original = payload()
    original['units'][0]['prepared_evidence_ids'][0] = 'E1'
    with pytest.raises(ValueError):
        pack_survey(original)


def test_valid_wire_for_different_originals_stops_before_client_or_exposure(tmp_path, monkeypatch):
    from ai_coach.coaching import survey_flow
    from ai_coach.coaching.survey import build_screening_plan
    from ai_coach.tests.test_coaching_flow import SweepStore
    store = SweepStore()
    plan = build_screening_plan(store)
    altered = deepcopy(plan['batches'][0]['payload'])
    altered['units'][0]['records'][0]['record']['unexpected'] = 'Different complete original'
    plan['batches'][0]['wire_payload'] = pack_survey(altered)
    monkeypatch.setattr(survey_flow, 'build_survey_plan', lambda _: plan)
    clients = []
    result = survey_flow.run_match(store, {'round_numbers': list(store.round_numbers)},
        tmp_path / 'mismatched-wire', lambda path: clients.append(path), lambda: None)
    assert result['failure_class'] == 'ValueError'
    assert clients == [] and result['count_attempts'] == result['generation_attempts'] == 0
    assert result['rounds_with_originals'] == 0 and result['confirmed_units'] == []


def test_eight_screenings_three_judgments_and_synthesis_finish_within_fourteen(tmp_path, monkeypatch):
    from ai_coach.coaching import survey_flow, contracts
    from ai_coach.coaching.survey import build_survey_plan
    from ai_coach.tests.test_coaching_flow import (
        SweepStore, Fake, real_archive, model_payload, screening_response, output, query,
    )
    store = SweepStore()
    store.round_numbers = tuple(range(1, 9))
    store.rounds = {n: store.rounds[n] for n in store.round_numbers}
    store.index = {'rounds': [a['descriptor'] for a in store.rounds.values()]}
    plan = build_survey_plan(store, max_rounds_per_batch=1, encode=True)
    assert len(plan['batches']) == 8
    monkeypatch.setattr(survey_flow, 'build_survey_plan', lambda _: plan)
    candidates = {}
    for number in (1, 3, 5):
        rows = store.load(number)['context']['model_input']['records']
        eid = next(f'E{i+1}' for i, r in enumerate(rows)
                   if r['availability_tick'] == number*100 and r['access'] == 'self_state')
        candidates[number] = {'candidate_id': f'C{number}', 'round': number,
            'decision_evidence_id': eid, 'observed_start_evidence_id': eid,
            'observed_end_evidence_id': eid, 'decision_support_evidence_ids': [eid],
            'execution_observation_evidence_ids': [eid], 'why_review': 'Synthetic transport case.'}

    class Client(Fake):
        def __init__(self):
            super().__init__([])
            self.requested_extra = False
            self.judgment_requests = []

        def post(self, path, body):
            if path == '/responses/input_tokens':
                return super().post(path, body)
            self.posts.append((path, deepcopy(body)))
            payload = model_payload(body)
            kind = body['text']['format']['name']
            if kind == 'coach_screening':
                number = payload['units'][0]['round']
                return output(screening_response(payload['units'], candidate=candidates.get(number)))
            if kind == 'coach_selection':
                ids = [c['candidate_id'] for c in payload['candidates']]
                assert len(ids) == 3
                return output({'considered_candidate_ids': ids, 'selected_ids': ids, 'limits': ['Fixture.']})
            if kind == 'coach_judgment':
                number = payload['round']
                self.judgment_requests.append((number, body['tool_choice']))
                if not self.requested_extra:
                    self.requested_extra = True
                    assert body['tool_choice'] == 'auto'
                    args = query(number)
                    args['evidence_ids'] = [payload['decision_context']['prepared_evidence_ids'][0]]
                    return output(calls=[{'type': 'function_call', 'name': 'read_match_evidence_batch',
                        'call_id': 'extra', 'arguments': canonical({'queries': [args]}).decode()}])
                eid = next(r['evidence_id'] for r in payload['decision_context']['records']
                           if r['access'] == 'self_state')
                ordinal = {1: 1, 3: 2, 5: 3}[number]
                return output({'schema_id': 'stratai.coach_judgment@1', 'case_id': f'J{ordinal:02}',
                    'round': number, 'cut_tick': number*100,
                    'interpretation': {'text': 'Fixture.', 'evidence_ids': [eid],
                                      'dependencies': [], 'uncertainty': ['Fixture.']},
                    'assessment': 'change' if number == 1 else 'maintain',
                    'recommendations': [{'actor_label': 'T3', 'at_tick': number*100,
                        'action': 'Fixture.', 'rationale': 'Fixture.', 'alternatives': [],
                        'evidence_ids': [eid], 'dependencies': []}] if number == 1 else [],
                    'limits': ['Fixture.']})
            assert kind == 'coach_summary'
            return output({'schema_id': 'stratai.coach_summary@1', 'summary': 'Fixture.',
                'priorities': [{'case_ids': ['J01'], 'reason': 'Fixture.', 'teaching': 'Fixture.'}],
                'limits': ['Fixture.']})

    fake = Client()
    result = survey_flow.run_match(store, {'round_numbers': list(store.round_numbers)},
        tmp_path / 'eight', lambda _: fake, lambda: None,
        compile_context=lambda n, t: real_archive(n, purpose='judgment', cut_offset=0))
    assert result['status'] == 'delivered', result
    assert result['judgments_completed'] == 3 and len(result['priorities']) == 1
    assert result['generation_attempts'] == result['count_attempts'] == contracts.CALL_CAP == 14
    assert fake.judgment_requests == [(1, 'auto'), (1, 'none'), (3, 'none'), (5, 'none')]
    from decimal import Decimal
    assert fake.closed and Decimal(result['unresolved_reserve_usd']) == 0
