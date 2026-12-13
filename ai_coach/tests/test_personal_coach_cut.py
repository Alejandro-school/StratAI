from copy import deepcopy
from hashlib import sha256
import gzip
import json
from types import SimpleNamespace

import pytest

from scripts import prepare_personal_coach_cut as personal
from scripts.prepare_personal_coach_cut import localize


def test_aliases_follow_ids_even_if_names_collide_and_retain_event_links():
    aliases = {'76561190000000001': '2', '76561190000000002': '7', 'steam:76561190000000001': '2'}
    raw = {
        'frames': [{'players': [
            {'steam_id': '76561190000000001', 'name': 'same'},
            {'steam_id': '76561190000000002', 'name': 'same'},
        ]}],
        'events': [{'source_event_ids': ['private-match:shot:41'], 'killer_name': 'same',
                    'killer_id': '76561190000000001'}],
        'shots': [{'source_event_id': 'private-match:shot:41', 'actor_id': 'steam:76561190000000001'}],
        'observations': [{'observer_id': '76561190000000001', 'affected_player_ids': ['76561190000000002']}],
        'last_nav_area': {'name': 'Canal'},
        'native_observers': [{'player_id': 76561190000000001}],
    }
    out = localize(raw, aliases, 'private-match', 'round-sample')
    assert out['frames'][0]['players'] == [{'steam_id': '2', 'name': 'P02'}, {'steam_id': '7', 'name': 'P07'}]
    assert out['events'][0]['killer_name'] == 'P02'
    assert out['last_nav_area']['name'] == 'Canal'
    assert out['native_observers'] == [{'player_id': '2'}]
    assert out['observations'] == [{'observer_id': '2', 'affected_player_ids': ['7']}]
    assert out['shots'] == [{'source_event_id': 'round-sample:shot:41', 'actor_id': '2'}]
    assert out['events'][0]['source_event_ids'] == [out['shots'][0]['source_event_id']]
    assert raw['frames'][0]['players'][0]['name'] == 'same'


@pytest.mark.parametrize('bad', [
    {'name': 'unknown', 'steam_id': 'not-in-roster'},
    {'reference': 'unexpected:76561190000000001'},
])
def test_unknown_private_fields_do_not_pass_into_an_aliased_cut(bad):
    with pytest.raises(ValueError):
        localize(bad, {}, 'match', 'case')


def test_recapture_joins_only_native_channels_and_rejects_mismatched_observer(tmp_path, monkeypatch):
    digest = '3' * 64
    expected_id = 'demo-' + digest[:20]
    directory = tmp_path / ('match_' + expected_id)
    canonical = directory / 'canonical'
    canonical.mkdir(parents=True)
    (canonical / 'manifest.json').write_text('{}')
    roster = [{'player_id': 'p', 'steam_id': '1'}]
    metadata = {'map_name': 'de_anubis', 'tick_rate': 64, 'map_config': {'scale': 1}}
    player = {'steam_id': '1', 'team': 'T', 'alive': True, 'x': 1, 'y': 2, 'z': 3, 'yaw': 4, 'pitch': 5}
    native = {'round': 1, 'start_tick': 8, 'end_tick': 50, 'frames': [{'tick': 12, 'players': [player]}]}
    other = {**deepcopy(native), 'utility_vision': {'observations': []}, 'sound_information': {'emissions': []},
             'winner': 'private-result'}
    compressed = gzip.compress(json.dumps({'match_id': expected_id, 'round': other}).encode())
    chapter_path = canonical / 'round.json.gz'
    chapter_path.write_bytes(compressed)
    (canonical / 'participants').write_text(json.dumps({'players': roster}))
    index = {'match_id': expected_id, 'metadata': metadata, 'rounds': [
        {'round_number': 1, 'path': chapter_path.name, 'sha256': sha256(compressed).hexdigest()},
    ]}
    (canonical / 'replay_index').write_text(json.dumps(index))
    bundle = SimpleNamespace(
        one=lambda k: SimpleNamespace(physical_path=canonical / k),
        many=lambda _: [SimpleNamespace(physical_path=chapter_path, relative_path=chapter_path.name)],
    )
    def load(physical, *, expected_match_id, expected_demo_checksum):
        assert (physical, expected_match_id, expected_demo_checksum) == (directory, expected_id, digest)
        return bundle
    monkeypatch.setattr(personal, 'load_direct_bundle_manifest', load)
    joined = deepcopy(native)
    result = personal.attach_local_capture(directory, digest, metadata, joined, roster, 12)
    assert set(joined) - set(native) == {'utility_vision', 'sound_information'}
    assert 'winner' not in joined
    assert result['round_sha256'] == index['rounds'][0]['sha256']
    native['frames'][0]['players'][0]['y'] = 999
    with pytest.raises(ValueError, match='observer frame differs'):
        personal.attach_local_capture(directory, digest, metadata, native, roster, 12)
