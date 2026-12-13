from copy import deepcopy
from hashlib import sha256
import json

import pytest

from ai_coach.coaching.preparation import prepare_match
from ai_coach.interpretation.replay_player_transport import canonical
from ai_coach.tests.test_replay_player_evidence import source, ROSTER


@pytest.fixture(autouse=True)
def temporary_root(tmp_path, monkeypatch):
    monkeypatch.setattr('ai_coach.coaching.preparation.tempfile.gettempdir', lambda: str(tmp_path))


def fixture(tmp_path):
    view = source()
    raw = {'round': 3, 'start_tick': 100, 'end_tick': 101,
           'frames': [deepcopy(view['frame'])], 'events': []}
    raw['frames'][0]['players'].append({'steam_id': '2', 'name': 'P02', 'team': 'CT',
                                      'alive': True, 'health': 100})
    native = {'metadata': {'tick_rate': 64}, 'rounds': [raw]}
    path = tmp_path/'source.json'
    path.write_bytes(canonical(native))
    out = tmp_path/'prepared'
    out.mkdir()
    return path, sha256(path.read_bytes()).hexdigest(), out, view


def test_preparation_admits_actual_data_and_declares_no_model_receipt(tmp_path):
    path, pin, out, view = fixture(tmp_path)
    calls = []
    def project(**kwargs):
        calls.append(kwargs)
        assert kwargs['tick'] == 101 and kwargs['target_id'] == '7'
        assert kwargs['participant_ref'] == 'M7' and kwargs['source_alias'] == 'fixture'
        assert sha256(kwargs['source'].read_bytes()).hexdigest() == kwargs['source_sha256']
        return view, {'roster': ROSTER, 'map_reference': None}, {'future_invariance': True}
    result = prepare_match(path, pin, target_id='7', source_alias='fixture', output=out, project=project)
    assert len(calls) == 1 and result['round_count'] == 1
    assert result['API_calls'] == 0 and result['originals_confirmed_received'] == 0
    manifest = json.loads((out/'manifest.json').read_bytes())
    assert len(manifest['rounds']) == 1 and manifest['rounds'][0]['records'] > 0
    from ai_coach.coaching.store import MatchStore
    store = MatchStore(out/'manifest.json', result['manifest_sha256'])
    initial = json.loads((out/'initial.json').read_bytes())
    assert store.verify_initial(initial)['rounds'] == 1
    assert store.load(3)['source_sha256'] == manifest['rounds'][0]['source_sha256']
    assert path.read_bytes() == canonical(json.loads(path.read_bytes()))


@pytest.mark.parametrize('failure', ['occupied', 'bad_pin', 'outside_temp'])
def test_preparation_rejects_invalid_destination_or_source_before_producer(tmp_path, failure, monkeypatch):
    path, pin, out, _ = fixture(tmp_path)
    if failure == 'occupied':
        (out/'keep.txt').write_text('keep')
    elif failure == 'bad_pin':
        pin = 'a'*64
    else:
        monkeypatch.setattr('ai_coach.coaching.preparation.tempfile.gettempdir', lambda: str(tmp_path/'elsewhere'))
    with pytest.raises(ValueError):
        prepare_match(path, pin, target_id='7', source_alias='fixture', output=out,
                      project=lambda **_: pytest.fail('producer must not run'))
    if failure == 'occupied':
        assert (out/'keep.txt').read_text() == 'keep'


def test_preparation_failure_retains_stopped_receipt(tmp_path):
    path, pin, out, _ = fixture(tmp_path)
    def broken(**kwargs):
        raise ValueError('fixture producer failure')
    with pytest.raises(ValueError, match='producer failure'):
        prepare_match(path, pin, target_id='7', source_alias='fixture', output=out, project=broken)
    receipt = json.loads((out/'preparation-receipt.json').read_bytes())
    assert receipt['status'] == 'stopped' and receipt['rounds_completed'] == 0
    assert receipt['API_calls'] == 0
    assert (out/'r03/round-source.local.json').exists()
