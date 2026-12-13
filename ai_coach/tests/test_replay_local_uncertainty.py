"""Known objective facts must not be reclassified as missing information."""
from copy import deepcopy

import jsonschema
import pytest

from ai_coach.interpretation.replay_local_uncertainty import LocalUncertaintySession as ReadingSession
from ai_coach.interpretation.replay_local_uncertainty import INTENT_LIMIT, local_limits
from ai_coach.interpretation import context_comparison_ollama as local
from ai_coach.tests.test_replay_attack_region import situated
from ai_coach.tests.test_replay_contextual_reading import decision
from ai_coach.tests.test_replay_grounded_reading import audit
from ai_coach.tests.test_context_comparison_ollama import FakeClient


def selected(access):
    result=decision(access)
    result['interpretation']['missing_information']=INTENT_LIMIT
    result['interpretation']['hypotheses'][0]['limits']=INTENT_LIMIT
    return result


@pytest.mark.parametrize('field',['limits','missing_information'])
def test_known_c4_state_cannot_be_selected_as_unknown(field):
    access=ReadingSession(situated([(-1400,750,-40)])).consultation()
    objective=next(f for f in access.initial()['situation'] if f['key']=='objective')
    assert objective['value']['state']=='dropped'
    choice=selected(access)
    card=choice['interpretation'] if field=='missing_information' else choice['interpretation']['hypotheses'][0]
    card[field]='No se conoce si el C4 ha sido plantado.'
    with pytest.raises((ValueError,jsonschema.ValidationError)):
        access.submit(choice)


def test_unknown_position_does_not_erase_known_carrier_or_planted_history():
    facts=[{'id':'current-objective','subject':None,'key':'objective','seconds_in_window':75,
        'status':'observed','value':{'state':'resolved','was_planted_this_round':True,
                                   'position_status':'unavailable'}}]
    original=deepcopy(facts);limits=local_limits(facts)
    assert not any(c.get('path')==['value','state'] for c in limits)
    position=next(c for c in limits if c.get('path')==['value','position_status'])
    assert position['value']=='unavailable' and position['source_fact_id']=='current-objective'
    assert 'posición actual' in position['text'] and facts==original
    facts[0]['value'].update(state='carried',carrier_id='6')
    assert not any(c.get('path')==['value','state'] for c in local_limits(facts))


@pytest.mark.parametrize('value',[None,{'state':'unknown'}])
def test_genuinely_unknown_objective_can_be_reported(value):
    candidates=local_limits([{'id':'objective','key':'objective','subject':None,
        'status':'unknown','seconds_in_window':1,'value':value}])
    assert any(c['text']=='El estado actual del C4 no está acreditado.' for c in candidates)


def test_unknown_enemy_total_does_not_claim_all_enemy_life_is_unknown():
    facts=[{'id':'uncertainty','subject':None,'key':'uncertainty','seconds_in_window':2,
        'status':'unknown','value':{'enemy_alive_count':'unknown','hidden_enemy_positions':'unknown'}}]
    candidates=local_limits(facts)
    assert any('recuento completo' in c['text'] for c in candidates)
    assert any('rivales ocultos' in c['text'] for c in candidates)


def test_limit_sources_are_current_even_when_history_is_available():
    from ai_coach.tests.test_replay_contextual_reading import historical_packet
    access=ReadingSession(historical_packet()).consultation()
    current={f['id'] for f in access.initial()['situation']}
    assert all(c['source_fact_id'] in current for c in access.limit_catalog() if c['kind']=='source_limit')


def test_local_limits_preserve_open_compatible_interpretations_and_offline_replay():
    session=ReadingSession(situated([(-1900,750,-40)]));access=session.consultation()
    choice=selected(access)
    source=next(c for c in access.limit_catalog() if c['kind']=='source_limit')
    choice['interpretation']['hypotheses'][0].update(hypothesis='Posible espera de coordinación.',limits=source['text'])
    another=deepcopy(choice['interpretation']['hypotheses'][0]);another['hypothesis']='Posible preparación de una entrada.'
    choice['interpretation']['hypotheses'].append(another)
    answers=[{'action':'finish','indices':[],'reading':choice}];access.submit(choice)
    while access.grounding_stage=='audit':
        answer=audit(access);answers.append(answer);access.complete_audit(answer)
    result=local.interpret(session,FakeClient(answers),version=local.LOCAL_UNCERTAINTY_VERSION)
    assert result['status']=='mechanically_valid' and result['local_calls']==4
    assert local.verify_replay(session,result)['causal_replay']
    live=session.consultation();reading=result['reading']
    live.submit(choice)
    while live.grounding_stage=='audit':live.complete_audit(audit(live))
    assert live.verify(reading)==result['verification']
    reading['interpretation'][0]['local_uncertainty']['limits']['source_fact_id']='invented'
    with pytest.raises(ValueError,match='differ'):live.verify(reading)


def test_protected_fact_sections_and_complete_initial_input_are_preserved():
    from ai_coach.interpretation.replay_grounded_reading import GroundedReadingSession
    from ai_coach.interpretation import replay_model_context as wire
    import json
    data=situated([(-1400,750,-40)]);snapshot=deepcopy(data)
    legacy=GroundedReadingSession(data).consultation();access=ReadingSession(data).consultation()
    before=legacy.initial();after=access.initial()
    assert all(after[k]==v for k,v in before.items() if k!='contextual_reading_contract')
    messages=local.initial_messages(access,version=local.LOCAL_UNCERTAINTY_VERSION)
    assert wire.unpack(json.loads(messages[1]['content']))==after
    assert data==snapshot and local.VERSION=='1.2.0-local.1'
    with pytest.raises(ValueError,match='local uncertainty'):local.initial_messages(access,version=local.GROUNDED_VERSION)
    with pytest.raises(ValueError,match='local uncertainty'):local.initial_messages(legacy,version=local.LOCAL_UNCERTAINTY_VERSION)
