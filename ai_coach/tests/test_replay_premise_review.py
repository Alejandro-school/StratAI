"""Inferences cannot pass as recorded causes or invent update transitions."""
import pytest
import jsonschema
from copy import deepcopy
import json

from ai_coach.interpretation.replay_premise_review import PremiseReviewSession as ReadingSession
from ai_coach.interpretation.replay_premise_review import update_conditions, RETROSPECTIVE, POSITIONS
from ai_coach.interpretation import context_comparison_ollama as local, replay_model_context as wire
from ai_coach.tests.test_replay_local_uncertainty import selected
from ai_coach.tests.test_replay_attack_region import situated
from ai_coach.tests.test_replay_grounded_reading import audit
from ai_coach.tests.test_context_comparison_ollama import FakeClient
from ai_coach.tests.test_replay_factual_life_context import after_death_packet


def choice_for(access):
    choice = selected(access)
    choice['interpretation']['hypotheses'][0].update(
        hypothesis='Podría tratarse de espera de coordinación.', would_change=RETROSPECTIVE)
    return choice


def reviewed(access):
    """Synthetic protocol exercise only; no semantic verdict is established."""
    answer = audit(access)
    source = access.audit_packet()['source_quotes'][0]
    schema = access.envelope_schema()['properties']['reading']['properties']['checks']['items']['properties']['dimensions']['properties']
    for field, assessment in answer['reading']['checks'][0]['dimensions'].items():
        if 'enum' in schema[field]:
            answer['reading']['checks'][0]['dimensions'][field] = deepcopy(schema[field]['enum'][0])
            continue
        if assessment['verdict'] == 'not_asserted':
            continue
        assessment['evidence'] = [source['fact_id']]
        assessment['source_check'] = {'source_quote': source['text'], 'claim_adds': 'Inferencia contextual por revisar.',
            'alternative_or_match': 'También puede existir otra intención compatible.', 'premises_match_source': True}
        if field == 'hypothesis':
            assessment['verdict'] = 'conditional_inference'
    return answer


@pytest.mark.parametrize('text', [
    'T ha ganado porque plantó el C4.',
    'P01 se mueve hacia una zona de plantación.',
    'El equipo coordina cobertura.',
])
def test_unqualified_assertions_cannot_be_submitted_as_hypotheses(text):
    access = ReadingSession(situated([(-1400,750,-40)])).consultation()
    choice = choice_for(access)
    choice['interpretation']['hypotheses'][0]['hypothesis'] = text
    with pytest.raises((ValueError, jsonschema.ValidationError)):
        access.submit(choice)


@pytest.mark.parametrize('text', [
    'Un desarme antes del plantado cambiaría esta lectura.',
    'Un sonido de explosión confirmaría el plantado.',
])
def test_impossible_or_unproved_updates_cannot_be_selected(text):
    access = ReadingSession(situated([(-1400,750,-40)])).consultation()
    choice = selected(access)
    choice['interpretation']['hypotheses'][0]['hypothesis'] = 'Podría tratarse de espera de coordinación.'
    choice['interpretation']['hypotheses'][0]['would_change'] = text
    with pytest.raises((ValueError, jsonschema.ValidationError)):
        access.submit(choice)


@pytest.mark.parametrize('phase,expected', [('ended', 1), ('preplant', 4), ('planted', 4), ('unknown', 1)])
def test_update_methods_follow_known_round_scope_without_reversing_history(phase, expected):
    facts = [{'key': 'round_context', 'value': {'phase': phase}}]
    choices = update_conditions(facts)
    assert len(choices) == expected and RETROSPECTIVE in choices
    assert (POSITIONS in choices) == (phase in ('preplant', 'planted'))


def test_ended_round_cannot_select_a_future_event_in_the_same_round():
    access = ReadingSession(after_death_packet()).consultation()
    choice = choice_for(access)
    choice['interpretation']['hypotheses'][0]['would_change'] = POSITIONS
    with pytest.raises(jsonschema.ValidationError):
        access.submit(choice)


def test_echoing_an_auditors_approval_without_source_contrast_is_rejected():
    access = ReadingSession(situated([(-1400,750,-40)])).consultation()
    access.submit(choice_for(access))
    with pytest.raises(jsonschema.ValidationError):
        access.complete_audit(audit(access))


def test_a_conditional_explanation_cannot_receive_observed_fact_approval():
    access = ReadingSession(situated([(-1400,750,-40)])).consultation()
    access.submit(choice_for(access)); answer = reviewed(access)
    answer['reading']['checks'][0]['dimensions']['hypothesis']['verdict'] = 'supported'
    with pytest.raises(jsonschema.ValidationError):
        access.complete_audit(answer)


def test_an_exact_source_quote_must_belong_to_a_cited_record():
    access = ReadingSession(situated([(-1400,750,-40)])).consultation()
    access.submit(choice_for(access)); answer = reviewed(access)
    quotes = access.audit_packet()['source_quotes']
    field = answer['reading']['checks'][0]['dimensions']['hypothesis']
    another = next(q for q in quotes if q['text'] != field['source_check']['source_quote'])
    field['source_check']['source_quote'] = another['text']
    with pytest.raises(ValueError, match='source quote'):
        access.complete_audit(answer)
    assert access._audit['checks']  # Rejected model judgments remain retained.


def test_unsupported_premises_block_even_when_the_model_also_approves():
    access = ReadingSession(situated([(-1400,750,-40)])).consultation()
    access.submit(choice_for(access)); answer = reviewed(access)
    answer['reading']['checks'][0]['dimensions']['hypothesis']['source_check']['premises_match_source'] = False
    with pytest.raises(ValueError, match='unsupported premises'):
        access.complete_audit(answer)


def test_open_alternatives_complete_input_and_offline_replay_survive():
    packet = situated([(-1900,750,-40)]); original = deepcopy(packet)
    session = ReadingSession(packet); access = session.consultation(); choice = choice_for(access)
    second = deepcopy(choice['interpretation']['hypotheses'][0])
    second['hypothesis'] = 'Es compatible con preparar una entrada.'
    choice['interpretation']['hypotheses'].append(second)
    messages = local.initial_messages(access, version=local.PREMISE_REVIEW_VERSION)
    assert wire.unpack(json.loads(messages[1]['content'])) == access.initial()
    answers = [{'action': 'finish', 'indices': [], 'reading': choice}]; access.submit(choice)
    while access.grounding_stage == 'audit':
        answer = reviewed(access); answers.append(answer); access.complete_audit(answer)
    result = local.interpret(session, FakeClient(answers), version=local.PREMISE_REVIEW_VERSION)
    assert result['status'] == 'mechanically_valid' and len(result['reading']['interpretation']) == 2
    assert local.verify_replay(session, result)['causal_replay']
    assert packet == original and local.VERSION == '1.2.0-local.1'
    assert result['verification']['contextual_factual_integrity'] == 'not_mechanically_established'
    result['verification']['premise_review_contract'] = 'invented'
    with pytest.raises(ValueError):
        local.verify_replay(session, result)


def test_new_version_is_opt_in_and_preserves_every_original_fact():
    from ai_coach.interpretation.replay_temporal_context import TemporalContextSession
    packet = situated([(-1400,750,-40)])
    previous = TemporalContextSession(packet).consultation(); access = ReadingSession(packet).consultation()
    assert all(access.initial()[k] == v for k,v in previous.initial().items() if k != 'contextual_reading_contract')
    with pytest.raises(ValueError, match='premise review'):
        local.initial_messages(previous, version=local.PREMISE_REVIEW_VERSION)
    with pytest.raises(ValueError, match='premise review'):
        local.initial_messages(access, version=local.TEMPORAL_CONTEXT_VERSION)


def test_known_source_gap_is_not_rejudged_by_the_model():
    access = ReadingSession(situated([(-1400,750,-40)])).consultation()
    choice = choice_for(access)
    text = 'La posición actual del C4 no está acreditada.'
    assert text in [c['text'] for c in access.limit_catalog()]
    choice['interpretation'] = {'status': 'insufficient', 'hypotheses': [], 'missing_information': text}
    access.submit(choice); answer = reviewed(access)
    assessment = answer['reading']['checks'][0]['dimensions']['missing_information']
    assert assessment['validation_origin'] == 'mechanical_catalogue'
    assert assessment['scope_provenance']['path'] == ['value', 'position_status']
    assert assessment['scope_provenance']['value'] == 'unavailable'
    assert 'source_check' not in assessment
    reading, verification = access.complete_audit(answer)
    assert access.verify(reading) == verification


def test_model_cannot_replace_mechanically_checked_update_or_limit():
    access = ReadingSession(situated([(-1400,750,-40)])).consultation()
    access.submit(choice_for(access)); answer = reviewed(access)
    field = answer['reading']['checks'][0]['dimensions']['would_change']
    assert field['validation_origin'] == 'mechanical_catalogue'
    field['quote'] = 'Un desarme antes del plantado confirma la victoria.'
    with pytest.raises(jsonschema.ValidationError):
        access.complete_audit(answer)
