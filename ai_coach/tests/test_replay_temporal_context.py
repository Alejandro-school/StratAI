"""Past events survive the current cut without becoming tactical causes."""
from copy import deepcopy
import json

import pytest

from ai_coach.interpretation.replay_temporal_context import TemporalContextSession as ReadingSession, chronology
from ai_coach.interpretation import context_comparison_ollama as local, replay_model_context as wire
from ai_coach.tests.test_replay_factual_life_context import after_death_packet
from ai_coach.tests.test_replay_local_uncertainty import selected
from ai_coach.tests.test_replay_grounded_reading import audit
from ai_coach.tests.test_context_comparison_ollama import FakeClient


def test_ended_round_preserves_dated_deaths_in_protected_evolution():
    access = ReadingSession(after_death_packet()).consultation()
    initial = access.initial()
    events = {f['id'] for f in initial['events'] if f['key'] in ('death', 'kill')}
    assert events and events <= set(initial['required_reading_facts']['evolution'])


@pytest.mark.parametrize('seconds,expected', [(1, 'before'), (2, 'same_time'), (3, 'after')])
def test_relations_compare_event_dates_with_the_completed_plant(seconds, expected):
    events = [dict(id='plant', key='bomb_plant', subject='P01', status='observed',
                   seconds_in_window=2, value={'state_after':'planted'}),
              dict(id='death', key='death', subject='P02', status='simulated',
                   seconds_in_window=seconds, value={'team':'CT'})]
    original = deepcopy(events)
    result = chronology(events)
    assert result['death_plant_relations'] == [['death', 'plant', expected]]
    assert events == original
    assert 'no causa de victoria' in result['scope']
    assert result['rows'] == chronology(list(reversed(events)))['rows']
    assert all('role' not in row[-1] and 'position' not in row[-1] for row in result['rows'])


def test_plant_attempt_is_not_a_completed_plant_or_death_anchor():
    event = dict(id='start', key='bomb_plant_start', subject='P01', status='observed',
                 seconds_in_window=1, value={'state_after':'planting'})
    result = chronology([event])
    assert result['rows'][0][3] == 'bomb_plant_start'
    assert result['death_plant_relations'] == []
    assert chronology([])['rows'] == []


def test_public_kill_and_simulated_death_keep_separate_sources_and_sides():
    access = ReadingSession(after_death_packet()).consultation()
    result = access.current_overview()['chronology']
    death = next(r for r in result['rows'] if r[3] == 'death')
    kill = next(r for r in result['rows'] if r[3] == 'kill')
    assert death[2] == 'simulated' and death[5] == {'team':'T'}
    assert kill[2] == 'observed' and kill[5]['victim_id'] == 'P01'
    assert kill[5]['victim_team'] == 'T' and kill[5]['killer_team'] == 'CT'
    assert death[0] == kill[0] == 6 / 64


def test_full_input_legacy_behavior_and_current_boundary_remain_reversible():
    from ai_coach.interpretation.replay_local_uncertainty import LocalUncertaintySession
    packet = after_death_packet(); original = deepcopy(packet)
    legacy = LocalUncertaintySession(packet).consultation()
    access = ReadingSession(packet).consultation()
    messages = local.initial_messages(access, version=local.TEMPORAL_CONTEXT_VERSION)
    assert wire.unpack(json.loads(messages[1]['content'])) == access.initial()
    assert access.initial()['events'] == legacy.initial()['events']
    assert 'event_index' in legacy.current_overview()
    assert 'event_index' not in access.current_overview()
    assert access.current_overview()['players'] == legacy.current_overview()['players']
    assert packet == original and local.VERSION == '1.2.0-local.1'
    with pytest.raises(ValueError, match='temporal context'):
        local.initial_messages(legacy, version=local.TEMPORAL_CONTEXT_VERSION)
    with pytest.raises(ValueError, match='temporal context'):
        local.initial_messages(access, version=local.LOCAL_UNCERTAINTY_VERSION)


def test_omitted_events_are_rendered_and_receipts_detect_tampering():
    session = ReadingSession(after_death_packet()); access = session.consultation()
    choice = selected(access)
    choice['interpretation']['hypotheses'][0]['hypothesis'] = 'Posible espera previa.'
    choice['evolution'] = []
    answers = [{'action':'finish', 'indices':[], 'reading':choice}]
    access.submit(choice)
    while access.grounding_stage == 'audit':
        answer = audit(access); answers.append(answer); access.complete_audit(answer)
    result = local.interpret(session, FakeClient(answers), version=local.TEMPORAL_CONTEXT_VERSION)
    assert result['status'] == 'mechanically_valid'
    events = {f['id'] for f in access.initial()['events']}
    assert events <= {c['evidence'][0] for c in result['reading']['evolution']}
    assert local.verify_replay(session, result)['causal_replay']
    result['reading']['evolution'][0]['text'] = 'Inventado'
    with pytest.raises(ValueError):
        local.verify_replay(session, result)


def test_future_event_is_rejected_before_building_the_chronology():
    data = after_death_packet()
    data['views'][0]['events'][0]['availability_tick'] = data['cut_tick'] + 1
    with pytest.raises(ValueError):
        ReadingSession(data)
