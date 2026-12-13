"""Every event witness stays dated and individually attributable."""
from copy import deepcopy

import pytest

from ai_coach.interpretation.replay_event_context import checked_events


def view():
    observations = [{'observer_id': who, 'tick': 100,
        'source': {'kind': 'go_calculated_contact', 'reference': f'contact:100:{who}:6'}}
        for who in ('1', '2')]
    return {'tick': 103, 'frame': {'players': [
        {'steam_id': '1', 'team': 'T'}, {'steam_id': '2', 'team': 'T'},
        {'steam_id': '3', 'team': 'T'}, {'steam_id': '6', 'team': 'CT'}]},
        'events': [{'id': 'fire', 'type': 'weapon_fire', 'tick': 102, 'availability_tick': 102,
            'actor_id': '6', 'actor_team': 'CT', 'knowledge': 'calculated_visual_event',
            'source': {'kind': 'demo_atomic_event', 'reference': 'fire', 'native_source': 'WeaponFire'},
            'observation': deepcopy(observations[0]), 'observations': observations}]}


def test_all_event_witnesses_survive_whitelist_without_granting_another_player_access():
    data = view()
    result = checked_events(data, 100)[0]
    assert result['observations'] == data['events'][0]['observations']
    assert [o['observer_id'] for o in result['observations']] == ['1', '2']
    assert result['observation'] == result['observations'][0]
    assert result['observations'] is not data['events'][0]['observations']


def test_legacy_single_witness_remains_supported():
    data = view()
    del data['events'][0]['observations']
    result = checked_events(data, 100)[0]
    assert result['observation'] == data['events'][0]['observation']
    assert 'observations' not in result


@pytest.mark.parametrize('mutation', ['future', 'rival', 'nonlocal', 'source', 'empty',
    'primary_mismatch', 'duplicate', 'different_sample', 'unordered'])
def test_invalid_additional_witness_is_rejected_instead_of_silently_dropped(mutation):
    data = view()
    event = data['events'][0]
    other = event['observations'][1]
    if mutation == 'future':
        other['tick'] = 103
    elif mutation == 'rival':
        other['observer_id'] = '6'
    elif mutation == 'nonlocal':
        other['observer_id'] = '76561199000000000'
    elif mutation == 'source':
        other['source']['kind'] = 'hidden_truth'
    elif mutation == 'empty':
        event['observations'] = []
    elif mutation == 'primary_mismatch':
        event['observation'] = deepcopy(other)
    elif mutation == 'duplicate':
        event['observations'].append(deepcopy(other))
    elif mutation == 'different_sample':
        other['tick'] = 101
    else:
        event['observations'].reverse()
        event['observation'] = deepcopy(event['observations'][0])
    with pytest.raises(ValueError, match='event observations'):
        checked_events(data, 100)
