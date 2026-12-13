"""A departed teammate's dated event does not become a hidden enemy event."""
from copy import deepcopy

import pytest

from ai_coach.interpretation.replay_reading_context import ReplayReadingSession
from ai_coach.interpretation.replay_event_context import checked_utility
from ai_coach.interpretation.place_volumes import load_reference, resolve
from ai_coach.tests.test_replay_factual_round_guards import factual_packet, factual_view
from ai_coach.tests.test_replay_information import packet as information_packet


def departed_packet(kind='bomb_carrier_snapshot'):
    first, last = factual_view(100), factual_view(104, 'ended')
    last['frame']['players'] = []
    policy = information_packet()['views'][0]['information']
    event = {'id': 'historical-own-event', 'type': kind, 'tick': 100, 'availability_tick': 100,
             'knowledge': 'own_team_objective_event', 'player_id': '1',
             'source': {'kind': 'demoinfocs_native_snapshot', 'reference': 'native-own-event'}}
    if kind != 'bomb_carrier_snapshot':
        event.pop('player_id')
        event.update(actor_id='1', actor_team='T', knowledge='own_team_event',
                     weapon='Glock-18', x=0, y=0, z=0, position_tick=100,
                     source={'kind': 'demo_atomic_event', 'reference': 'native-own-event', 'native_source': 'weapon_fire'})
        if kind == 'player_hurt':
            event.update(victim_id='1', victim_team='T', damage=0, health=100)
        if kind == 'grenade_throw':
            event.pop('weapon')
            event.update(utility_type='smoke', projectile_id='9')
            event['source']['native_source'] = 'GrenadeProjectileThrow'
    for view in (first, last):
        view['schema_id'] = 'stratai.team_replay_projection@9'
        view['events'] = [deepcopy(event)]
        view['information'] = {**deepcopy(policy), 'round_start_tick': 100,
            'known_team_players': [{'player_id': '1', 'team': 'T', 'observation_tick': 100,
                'source': {'kind': 'demo_replay_frame', 'reference': 'round:1:frame:100:player:1'}}],
            'observations': [], 'contacts': [], 'by_player': [{'player_id': '1', 'observation_ids': []}]}
        view['frame']['last_seen_markers'] = []
    data = factual_packet(first, last)
    data['schema_id'] = 'stratai.replay_context_input@7'
    return data


@pytest.mark.parametrize('kind', ['bomb_carrier_snapshot', 'weapon_fire', 'player_hurt'])
def test_dated_own_event_survives_departure_without_inventing_a_current_player(kind):
    session = ReplayReadingSession(departed_packet(kind))
    current = session.consultation().initial()
    assert not any(f['key'] == 'own_player' for f in current['situation'])
    assert next(f for f in current['situation'] if f['key'] == 'own_alive_count')['value'] == 0
    assert any(event['subject'] == 'P01' for event in current['events'])


@pytest.mark.parametrize('mutation', ['unknown', 'future_witness', 'missing_witness'])
def test_historical_actor_requires_a_valid_own_witness_no_later_than_the_event(mutation):
    data = departed_packet()
    view = data['views'][-1]
    if mutation == 'unknown':
        view['events'][0]['player_id'] = '2'
    elif mutation == 'future_witness':
        record = view['information']['known_team_players'][0]
        record.update(observation_tick=101, source={'kind': 'demo_replay_frame', 'reference': 'round:1:frame:101:player:1'})
    else:
        view['information']['known_team_players'] = []
        view['information']['by_player'] = []
    with pytest.raises(ValueError, match='hidden objective actor'):
        ReplayReadingSession(data)


def test_an_actor_without_information_contract_keeps_the_original_guard():
    data = departed_packet()
    data['schema_id'] = 'stratai.replay_context_input@6'
    for view in data['views']:
        view['schema_id'] = 'stratai.team_replay_projection@8'
        view.pop('information')
    with pytest.raises(ValueError, match='hidden objective actor'):
        ReplayReadingSession(data)


def test_departed_thrower_keeps_a_dated_own_utility_origin():
    data = departed_packet('grenade_throw')
    data['views'][-1]['frame']['projectiles'] = [{
        'id': '9', 'type': 'smoke', 'thrower_id': '1', 'x': 0, 'y': 0, 'z': 0,
        'observation_tick': 104, 'availability_tick': 104, 'knowledge': 'simulated_team_utility_tracking',
        'source': {'kind': 'demo_projectile_state', 'reference': 'frame:104:projectile:9'}}]
    current = ReplayReadingSession(data).consultation().initial()
    utility = next(f for f in current['situation'] if f['key'] == 'own_utility_tracking')
    assert utility['value']['projectiles'][0]['thrower_id'] == '1'
    # A later own witness cannot retroactively authorize the launch.
    record = data['views'][-1]['information']['known_team_players'][0]
    record.update(observation_tick=101, source={'kind': 'demo_replay_frame', 'reference': 'round:1:frame:101:player:1'})
    with pytest.raises(ValueError):
        ReplayReadingSession(data)


def test_departed_visual_observer_is_bound_at_observation_not_event_time():
    data = departed_packet('weapon_fire')
    event = data['views'][-1]['events'][0]
    event.update(actor_id='6', actor_team='CT', knowledge='calculated_visual_event', tick=102,
                 availability_tick=102, position_tick=100,
                 observation={'observer_id': '1', 'tick': 100,
                    'source': {'kind': 'go_calculated_contact', 'reference': 'contact:100:1:6'}})
    data['views'][0]['events'] = []
    ReplayReadingSession(data)
    record = data['views'][-1]['information']['known_team_players'][0]
    record.update(observation_tick=101, source={'kind': 'demo_replay_frame', 'reference': 'round:1:frame:101:player:1'})
    with pytest.raises(ValueError, match='unobserved enemy event'):
        ReplayReadingSession(data)


def test_current_rival_cannot_be_reclassified_from_a_historical_own_claim():
    data = departed_packet()
    rival = deepcopy(data['views'][0]['frame']['players'][0])
    rival.update(team='CT', knowledge='calculated_visual_contact', has_c4=False,
                 observation_tick=104, availability_tick=104)
    rival['place'] = {**resolve(rival, load_reference(), map_name='de_mirage', xy_precision=0),
                      'observation_tick': 104, 'availability_tick': 104, 'xy_precision': 0}
    data['views'][-1]['frame']['players'] = [rival]
    with pytest.raises(ValueError, match='rival as known teammate'):
        ReplayReadingSession(data)


@pytest.mark.parametrize('role', ['actor', 'victim', 'observer'])
def test_present_player_first_known_later_cannot_authorize_earlier_events(role):
    data = departed_packet('player_hurt' if role == 'victim' else 'weapon_fire')
    view = data['views'][-1]
    view['frame']['players'] = factual_view(104, 'ended')['frame']['players']
    record = view['information']['known_team_players'][0]
    record.update(observation_tick=101, source={'kind': 'demo_replay_frame', 'reference': 'round:1:frame:101:player:1'})
    if role == 'observer':
        data['views'][0]['events'] = []
        view['events'][0].update(actor_id='6', actor_team='CT', knowledge='calculated_visual_event',
            tick=102, availability_tick=102, position_tick=100,
            observation={'observer_id': '1', 'tick': 100,
                'source': {'kind': 'go_calculated_contact', 'reference': 'contact:100:1:6'}})
    with pytest.raises(ValueError):
        ReplayReadingSession(data)
    # The exact same witness at the observation/event frontier is admissible.
    record.update(observation_tick=100, source={'kind': 'demo_replay_frame', 'reference': 'round:1:frame:100:player:1'})
    ReplayReadingSession(data)


@pytest.mark.parametrize('invalid', ['future_origin', 'enemy_origin'])
def test_utility_requires_own_origin_available_before_its_snapshot(invalid):
    view = factual_view(104, 'ended')
    view['tick'] = 106
    view['frame']['projectiles'] = [{'id': '9', 'type': 'smoke', 'thrower_id': '1', 'x': 0, 'y': 0,
        'observation_tick': 104, 'availability_tick': 104, 'knowledge': 'simulated_team_utility_tracking',
        'source': {'kind': 'demo_projectile_state', 'reference': 'frame:104:projectile:9'}}]
    known = [{'player_id': '1', 'observation_tick': 100}]
    event = {'type': 'grenade_throw', 'projectile_id': '9', 'actor_id': '1', 'actor_team': 'T',
             'knowledge': 'own_team_event', 'tick': 104}
    assert checked_utility(view, [event], known)['projectiles']
    if invalid == 'future_origin':
        event['tick'] = 105
    else:
        event.update(tick=100, actor_team='CT', knowledge='calculated_visual_event')
        known[0]['observation_tick'] = 101
    with pytest.raises(ValueError, match='utility origin absent'):
        checked_utility(view, [event], known)
