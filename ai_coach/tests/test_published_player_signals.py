import gzip
import json

from ai_coach.datasets.published_player_signals import enrich_published_round


def test_published_signals_use_dated_self_states_and_conceal_flash_source():
    roster = [{'player_id': 'player-a', 'steam_id': '22'}]
    round_data = {'round': 3, 'event_context': {'schema_id': 'stratai.replay_events@1', 'events': []},
                  'frames': [{'tick': t, 'players': [{'steam_id': '22', 'team': 'T', 'alive': True}]}
                             for t in (100, 104, 108)]}
    files = {}

    def save(name, rows):
        raw = ''.join(json.dumps(row) + '\n' for row in rows).encode()
        files['canonical/' + name] = gzip.compress(raw) if name.endswith('.gz') else raw

    def snapshot(tick, blind, **changes):
        return {'schema_id': 'stratai.tactical_physical_observation@1', 'round_number': 3,
                'tick': tick, 'availability_tick': tick, 'visibility_scope': 'self',
                'join_keys': {'observer_id': 'player-a', 'subject_id': 'player-a'},
                'status': 'observed', 'source': 'replay_player_state',
                'state': {'team': 'T', 'alive': True, 'is_blind': blind,
                          'field_availability': {'is_blind': 'observed'}}, **changes}

    save('states/tactical/observed.jsonl.gz', [snapshot(100, False), snapshot(104, True),
                                               snapshot(108, False, availability_tick=110)])
    area = {'schema_id': 'stratai.player_state@3', 'round_number': 3, 'player_id': 'player-a',
            'side': 't', 'is_alive': True, 'area': 'Canal', 'tick': 101}
    save('states/player_states/round_003.jsonl', [area, dict(area, tick=109, area='Main')])
    victim = {'player_id': 'player-a', 'side': 't', 'player_status': 'observed', 'player_source': 'player_flashed',
              'blind_correlation': {'status': 'observed', 'source': 'projectile_entity'}}
    flash = {'schema_id': 'stratai.utility_event@2', 'event_type': 'utility_throw', 'event_id': 'flash-1',
             'round_number': 3, 'utility_type': 'flashbang', 'thrower_player_id': 'secret-thrower',
             'lifecycle': {'detonation': {'tick': 102, 'status': 'observed', 'source': 'flash_explode'}},
             'affected_players': [victim]}
    save('events/utility_events.jsonl', [flash, dict(flash, event_id='unproven', affected_players=[
        dict(victim, blind_correlation={'status': 'unavailable'})])])
    enrich_published_round(round_data, roster, files)
    enrich_published_round(round_data, roster, files)
    first, affected, later = [frame['players'][0] for frame in round_data['frames']]
    assert first['blind_state']['is_blind'] is False and 'last_nav_area' not in first
    assert affected['blind_state']['is_blind'] is True and 'blind_state' not in later
    assert affected['last_nav_area'] == later['last_nav_area'] == {
        'name': 'Canal', 'source': 'canonical.player_states', 'observation_tick': 101, 'availability_tick': 101}
    event, = round_data['event_context']['events']
    assert event['victim_id'] == '22' and event['tick'] == 102 and event['availability_tick'] == 104
    assert event['type'] == 'player_flashed' and 'secret-thrower' not in json.dumps(round_data)
