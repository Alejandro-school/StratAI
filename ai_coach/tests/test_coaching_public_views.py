"""Public working copies cannot change approved match facts at a flow boundary."""
from copy import deepcopy
import json

import pytest

from ai_coach.coaching import flow
from ai_coach.coaching.store import MatchStore
from ai_coach.tests.test_coaching_flow import Fake, output
from ai_coach.tests.test_coaching_store import bundle


def loaded(bundle):
    store = MatchStore(bundle['path'], bundle['pin'])
    return store, store.build_initial()


def mutate(store, field):
    if field == 'index':
        store.index['rounds'][-1]['end_tick'] = 0
    elif field == 'descriptors':
        store.descriptors[1]['end_tick'] += 1
    elif field == 'reports':
        store.reports[1]['source_sha256'] = 'b'*64
    elif field == 'source_alias':
        store.source_alias = 'foreign'
    elif field == 'participant_ref':
        store.participant_ref = 'M2'
    elif field == 'numeric_type':
        store.index['rounds'][0]['round'] = True
    else:
        store.round_numbers = tuple(reversed(store.round_numbers))


@pytest.mark.parametrize('field', ['index', 'descriptors', 'reports', 'source_alias',
                                  'participant_ref', 'round_numbers', 'numeric_type'])
def test_all_public_views_are_checked_against_private_approval(bundle, field):
    store, initial = loaded(bundle)
    before = deepcopy(store.load(1))
    mutate(store, field)
    with pytest.raises(ValueError, match='public.*approved'):
        store.verify_initial(initial)
    assert store.load(1) == before


def reading():
    return {'round_reviews': [{'round': n, 'coverage': 'Index only.',
        'status': 'insufficient', 'evidence_ids': []} for n in (1, 13)],
        'candidates': [], 'limits': ['Synthetic local transport; no tactical evaluation.']}


def test_mutation_before_run_is_rejected_before_any_client_factory(bundle, tmp_path):
    store, initial = loaded(bundle)
    mutate(store, 'round_numbers')
    with pytest.raises(ValueError, match='public.*approved'):
        flow.run_match(store, initial, tmp_path/'before',
            lambda _: pytest.fail('factory must not run'), lambda: None)


def test_mutation_by_recheck_is_rejected_before_first_factory(bundle, tmp_path):
    store, initial = loaded(bundle)
    calls = []
    def factory(folder):
        calls.append(folder)
        return Fake([output(reading())])
    result = flow.run_match(store, initial, tmp_path/'recheck',
        factory, lambda: mutate(store, 'index'))
    assert calls == []
    assert result['status'] == 'stopped' and result['count_attempts'] == 0
    assert result['generation_attempts'] == 0


def test_mutation_after_count_is_rejected_before_generation(bundle, tmp_path):
    store, initial = loaded(bundle)
    class Mutating(Fake):
        def post(self, path, body):
            value = super().post(path, body)
            if path == '/responses/input_tokens':
                mutate(store, 'reports')
            return value
    client = Mutating([output(reading())])
    result = flow.run_match(store, initial, tmp_path/'after-count', lambda _: client, lambda: None)
    assert result['status'] == 'stopped'
    assert [path for path, _ in client.posts] == ['/responses/input_tokens']
    assert result['count_attempts'] == 1 and result['generation_attempts'] == 0


def test_mutation_between_turns_stops_before_next_factory(bundle, tmp_path):
    store, initial = loaded(bundle)
    query = {'round_number': 1, 'mode': 'records', 'evidence_ids': [], 'kinds': ['player_state'],
             'accesses': ['self_state'], 'from_tick': None, 'before_tick': None, 'cursor': None, 'limit': 1}
    tool = {'type': 'function_call', 'name': 'read_match_evidence_batch', 'call_id': 'one',
            'arguments': json.dumps({'queries': [query]})}
    client = Fake([output(calls=[tool]), output(reading())])
    calls = []
    def recheck():
        if len(client.posts) >= 2:
            mutate(store, 'participant_ref')
    def factory(folder):
        calls.append(folder)
        return client
    result = flow.run_match(store, initial, tmp_path/'between', factory, recheck)
    assert result['status'] == 'stopped' and len(calls) == 1
    assert result['count_attempts'] == result['generation_attempts'] == 1


@pytest.mark.parametrize('with_tool', [False, True])
def test_mutation_in_generation_response_cannot_reach_tool_or_final_acceptance(bundle, tmp_path, with_tool):
    store, initial = loaded(bundle)
    tool = {'type': 'function_call', 'name': 'read_match_evidence_batch', 'call_id': 'one',
        'arguments': json.dumps({'queries': [{'round_number': 1, 'mode': 'records', 'evidence_ids': [],
            'kinds': ['player_state'], 'accesses': ['self_state'], 'from_tick': None,
            'before_tick': None, 'cursor': None, 'limit': 1}]})}
    class Mutating(Fake):
        def post(self, path, body):
            value = super().post(path, body)
            if path == '/responses':
                mutate(store, 'descriptors')
            return value
    client = Mutating([output(calls=[tool]) if with_tool else output(reading()), output(reading())])
    loads, original_load = [], store.load
    def load(number):
        if len(client.posts) >= 2:
            loads.append(number)
        return original_load(number)
    store.load = load
    result = flow.run_match(store, initial, tmp_path/f'response-{with_tool}', lambda _: client, lambda: None)
    assert result['status'] == 'stopped' and result['discovery_delivered'] is False
    assert loads == []
