"""Execution must preserve open interpretation and review actual abstention."""
from copy import deepcopy
import json
import pytest
import jsonschema

from ai_coach.interpretation.replay_contextual_decision import ContextualDecisionSession as ReadingSession
from ai_coach.interpretation import context_comparison_ollama as local, replay_model_context as wire
from ai_coach.tests.test_replay_attack_region import situated
from ai_coach.tests.test_replay_premise_review import choice_for
from ai_coach.tests.test_context_comparison_ollama import FakeClient
from ai_coach.tests.test_replay_contextual_reading import intermediate_packet


def access_for():
    return ReadingSession(situated([(-1400, 750, -40)])).consultation()


def draft_schema(access):
    return access.envelope_schema()['anyOf'][0]['properties']['reading']['properties']['interpretation']['anyOf']


def choice_with_basis(access, status='hypotheses'):
    choice = choice_for(access)
    decision = choice['interpretation']
    decision.update(contextual_basis='Las posiciones propias permiten contrastar explicaciones compatibles con límites.',
                    context_evidence=[next(f['id'] for f in access.initial()['situation'] if f['key'] == 'own_player')])
    if status == 'insufficient':
        decision.update(status=status, hypotheses=[])
    return choice


def checked(access):
    """Synthetic audit only: never evidence of tactical interpretation quality."""
    packet = access.audit_packet()
    rules = access.envelope_schema()['properties']['reading']['properties']['checks']['items']['properties']['dimensions']['properties']
    source = next(row for row in packet['source_quotes'] if row['fact_id'] in packet['target_card']['evidence'])
    dimensions = {}
    for field, rule in rules.items():
        if 'enum' in rule:
            dimensions[field] = deepcopy(rule['enum'][0])
        elif rule['properties']['verdict']['enum'] == ['not_asserted']:
            dimensions[field] = {'quote': '', 'evidence': [], 'reason': 'No se afirma contraevidencia.', 'verdict': 'not_asserted'}
        else:
            dimensions[field] = {'quote': rule['properties']['quote']['enum'][0], 'evidence': [source['fact_id']],
                'reason': 'Ejercicio sintético del protocolo.', 'verdict': 'conditional_inference',
                'source_check': {'source_quotes': [deepcopy(source)], 'claim_adds': 'Una explicación o valoración contextual abierta.',
                    'alternative_or_match': 'Otras explicaciones siguen abiertas.', 'premises_match_source': True}}
    return {'action': 'audit', 'indices': [], 'reading': {'checks': [{'target': packet['targets'][0], 'dimensions': dimensions}]}}


def test_last_consultation_cannot_remove_the_hypothesis_option():
    access = ReadingSession(intermediate_packet()).consultation()
    assert access.available_indices('history')
    access._remaining_model_calls = 3
    assert len(access.envelope_schema()['anyOf']) == 1
    modes = {decision['properties']['status']['const'] for decision in draft_schema(access)}
    assert modes == {'hypotheses', 'insufficient'}


def test_insufficient_execution_budget_is_not_a_contextual_abstention():
    access = access_for()
    access._remaining_model_calls = 2
    with pytest.raises(ValueError, match='execution budget'):
        access.envelope_schema()


def test_positive_context_and_decision_reason_are_required_even_for_abstention():
    access = access_for()
    choice = choice_for(access)
    choice['interpretation'] = {'status': 'insufficient', 'hypotheses': [],
                               'missing_information': access.limit_catalog()[0]['text']}
    with pytest.raises(jsonschema.ValidationError):
        access.submit(choice)


def test_allowed_literals_are_in_the_messages_not_only_the_decoder():
    access = access_for()
    messages = local.initial_messages(access, version=local.CONTEXTUAL_DECISION_VERSION)
    body = local.request_body(access, messages, local.Config())
    text = local.compact(body['messages'])
    assert all(row['text'] in text for row in access.limit_catalog())


@pytest.mark.parametrize('status', ['hypotheses', 'insufficient'])
def test_both_decisions_can_finish_without_forcing_a_tactical_answer(status):
    packet = situated([(-1900, 750, -40)])
    original = deepcopy(packet)
    session = ReadingSession(packet)
    access = session.consultation()
    choice = choice_with_basis(access, status)
    messages = local.initial_messages(access, version=local.CONTEXTUAL_DECISION_VERSION)
    assert wire.unpack(json.loads(messages[1]['content'])) == access.initial()
    answers = [{'action': 'finish', 'indices': [], 'reading': choice}]
    access.submit(choice)
    while access.grounding_stage == 'audit':
        answer = checked(access)
        answers.append(answer)
        access.complete_audit(answer)
    result = local.interpret(session, FakeClient(answers), version=local.CONTEXTUAL_DECISION_VERSION)
    assert result['status'] == 'mechanically_valid'
    assert local.verify_replay(session, result)['causal_replay']
    assert result['reading']['interpretation'][0]['contextual_decision']['contextual_basis'] == choice['interpretation']['contextual_basis']
    assert result['verification']['persistent_review_memory'] == 'not_connected'
    assert result['verification']['model_weights_updated'] is False
    assert packet == original


def test_an_exact_gap_does_not_automatically_approve_the_abstention():
    access = access_for()
    access.submit(choice_with_basis(access, 'insufficient'))
    answer = checked(access)
    del answer['reading']['checks'][0]['dimensions']['contextual_basis']
    with pytest.raises(jsonschema.ValidationError):
        access.complete_audit(answer)


def test_an_irrelevant_abstention_can_be_rejected_and_the_judgment_is_retained():
    access = access_for()
    access.submit(choice_with_basis(access, 'insufficient'))
    answer = checked(access)
    field = answer['reading']['checks'][0]['dimensions']['contextual_basis']
    field['verdict'] = 'unsupported'
    field['source_check']['premises_match_source'] = False
    with pytest.raises(ValueError, match='grounding'):
        access.complete_audit(answer)
    assert access._audit['checks'] == answer['reading']['checks']


@pytest.mark.parametrize('variant', ['unknown', 'undelivered', 'duplicate'])
def test_context_basis_requires_known_nonduplicated_actual_evidence(variant):
    access = access_for()
    choice = choice_with_basis(access)
    ids = choice['interpretation']['context_evidence']
    if variant == 'unknown':
        ids[:] = [next(f['id'] for f in access.initial()['situation'] if f['status'] == 'unknown')]
    elif variant == 'undelivered':
        ids[:] = ['S99999:3']
    else:
        ids.append(ids[0])
    with pytest.raises(jsonschema.ValidationError):
        access.submit(choice)


@pytest.mark.parametrize('text', ['Hay dos defensores esperando.', 'Hay ２ defensores esperando.'])
def test_unprotected_quantities_cannot_move_to_the_decision_basis(text):
    access = access_for()
    choice = choice_with_basis(access)
    choice['interpretation']['contextual_basis'] = text
    with pytest.raises((ValueError, jsonschema.ValidationError)):
        access.submit(choice)


def test_new_session_requires_its_own_adapter_and_preserves_legacy_defaults():
    access = access_for()
    with pytest.raises(ValueError, match='contextual decision'):
        local.initial_messages(access, version=local.PREMISE_REVIEW_VERSION)
    assert local.VERSION == '1.2.0-local.1'


def test_numeric_reference_ids_are_prevented_during_basis_decoding():
    access = access_for()
    choice = choice_with_basis(access)
    choice['interpretation']['contextual_basis'] = 'Los eventos E1-E3 explican el contexto.'
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({'action': 'finish', 'indices': [], 'reading': choice}, access.envelope_schema())


def test_open_review_can_quote_the_union_of_distinct_cited_sources():
    access = access_for()
    access.submit(choice_with_basis(access))
    answer = checked(access)
    field = answer['reading']['checks'][0]['dimensions']['hypothesis']
    sources = access.audit_packet()['source_quotes'][:2]
    field['evidence'] = [row['fact_id'] for row in sources]
    field['source_check'].pop('source_quote', None)
    field['source_check']['source_quotes'] = deepcopy(sources)
    access.complete_audit(answer)
    assert access._audit['checks'][0]['dimensions']['hypothesis']['source_check']['source_quotes'] == sources


def test_multisource_audit_cannot_cite_an_unquoted_source():
    access = access_for()
    access.submit(choice_with_basis(access))
    answer = checked(access)
    field = answer['reading']['checks'][0]['dimensions']['hypothesis']
    field['evidence'].append(next(row['fact_id'] for row in access.audit_packet()['source_quotes'] if row['fact_id'] not in field['evidence']))
    with pytest.raises(ValueError, match='quote coverage'):
        access.complete_audit(answer)

