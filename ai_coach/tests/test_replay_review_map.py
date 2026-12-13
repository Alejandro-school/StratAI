"""Map-only native positions cannot alter protected/model facts or leak future."""
from copy import deepcopy
import json

import pytest

from ai_coach.datasets.replay_review_map import validate_map_review
from ai_coach.datasets.replay_review_sessions import start_review, advance_review, seal_original
from ai_coach.tests.test_replay_review_sessions import source, original
from ai_coach.tests.test_replay_experiences import episode


def annotation(pin='a'*64):
    return dict(schema_id='stratai.replay_review_map@1', input_sha256=pin,
        native_witness_sha256='b'*64, round=1, start_tick=100, cut_tick=100, tick_rate=64,
        origins=[dict(event_reference='combat-r001-e000001-1', tick=100,
            killer_id='3', victim_id='1', x=0, y=40)])


def checked(record, evidence=None):
    return validate_map_review(record, source_hash='a'*64, start_tick=100,
        cut_tick=100, tick_rate=64, round_number=1, evidence=evidence)


def test_map_requires_exact_public_kill_binding_and_preserves_inputs():
    record = annotation()
    evidence = {'events': [dict(key='kill', value={**record['origins'][0],
        'source': {'reference': record['origins'][0]['event_reference']}})]}
    before = deepcopy(evidence)
    assert checked(record, evidence)['origins'][0]['x'] == 0
    assert evidence == before
    evidence['events'][0]['value']['killer_id'] = '4'
    with pytest.raises(ValueError, match='kill binding'):
        checked(record, evidence)


@pytest.mark.parametrize('change', [
    {'input_sha256': 'c'*64}, {'native_witness_sha256': 'bad'}, {'future': True},
    {'round': True}, {'start_tick': 99}, {'cut_tick': 101}, {'tick_rate': 32}, {'origins': {}},
])
def test_map_rejects_unbound_frontier_permissions_and_fields(change):
    with pytest.raises(ValueError):
        checked({**annotation(), **change})


@pytest.mark.parametrize('change', [{'x': True}, {'x': '2'}, {'x': float('nan')},
    {'y': float('inf')}, {'tick': 101}, {'tick': True}, {'killer_id': '76561198000000001'},
    {'killer_id': '11'}, {'killer_id': '99'},
    {'victim_id': 1}, {'event_reference': 'nearby-sound'}, {'extra': 'hidden'}])
def test_map_rejects_unsafe_or_nonlocal_origins(change):
    record = annotation()
    record['origins'][0].update(change)
    with pytest.raises(ValueError):
        checked(record)


def test_map_duplicate_and_absent_kill_are_rejected():
    record = annotation()
    with pytest.raises(ValueError):
        checked(record, {'events': []})
    record['origins'] *= 2
    with pytest.raises(ValueError):
        checked(record)


def test_optional_map_is_outside_evidence_and_carries_exact_T0_help_into_T1(tmp_path):
    _, t0, t1 = episode()
    p0, pin = source(tmp_path, t0, 'input.json')
    record = annotation(pin)
    record['origins'] = []
    map_path, map_pin = source(tmp_path, record, 'map.json')
    root = tmp_path / 'map-review'
    root.mkdir()
    state = start_review(p0, pin, root, map_source=map_path, map_hash=map_pin)
    plain_root = tmp_path / 'plain'
    plain_root.mkdir()
    plain = start_review(p0, pin, plain_root)
    assert state['evidence_id'] == plain['evidence_id']
    assert state['history_hashes'] == plain['history_hashes']
    assert state['html_sha256'] != plain['html_sha256']
    assert state['map_review'] == record
    seal_original(root, original(tmp_path, state), synthetic=True)
    p1, h1 = source(tmp_path, t1, 'input1.json')
    second = advance_review(root, p1, h1)
    assert second['map_review'] == record
    assert second['map_review']['cut_tick'] == 100 < second['cut_tick']
    assert 'native_witness_sha256' in (root / 'T1/review.html').read_text(encoding='utf-8')


def test_map_requires_pin_and_rejects_tampered_control(tmp_path):
    _, t0, t1 = episode()
    p0, pin = source(tmp_path, t0, 'input.json')
    record = annotation(pin)
    record['origins'] = []
    path, map_pin = source(tmp_path, record, 'map.json')
    root = tmp_path / 'delivery'
    root.mkdir()
    with pytest.raises(ValueError):
        start_review(p0, pin, root, map_source=path)
    state = start_review(p0, pin, root, map_source=path, map_hash=map_pin)
    seal_original(root, original(tmp_path, state), synthetic=True)
    state_path = root / 'coordinator/T0-state.json'
    private = json.loads(state_path.read_bytes())
    private['map_review']['origins'] = annotation()['origins']
    state_path.write_text(json.dumps(private), encoding='utf-8')
    p1, h1 = source(tmp_path, t1, 'input1.json')
    with pytest.raises(ValueError, match='retained map annotation changed'):
        advance_review(root, p1, h1)
    assert not (root / 'T1').exists()


@pytest.mark.parametrize('mutation', ['x', 'provenance', 'cut', 'removed'])
def test_native_help_with_real_public_kill_is_retained_and_bound_to_HTML(tmp_path, mutation):
    _, t0, t1 = episode()
    event = dict(id='combat-r001-e000001-1-0', type='kill', tick=100, availability_tick=100,
        killer_id='3', killer_team='CT', victim_id='1', victim_team='T', weapon='AK-47',
        knowledge='public_killfeed', source={'kind': 'demo_kill_event', 'reference': 'combat-r001-e000001-1'})
    for packet in (t0, t1):
        for view in packet['views']:
            view['events'] = [deepcopy(event)]
    p0, pin = source(tmp_path, t0, 'input.json')
    path, map_pin = source(tmp_path, annotation(pin), 'map.json')
    root = tmp_path / 'delivery'
    root.mkdir()
    state = start_review(p0, pin, root, map_source=path, map_hash=map_pin)
    seal_original(root, original(tmp_path, state), synthetic=True)
    p1, h1 = source(tmp_path, t1, 'input1.json')
    next_state = advance_review(root, p1, h1)
    assert next_state['map_review'] == state['map_review']
    private = deepcopy(state)
    if mutation == 'x':
        private['map_review']['origins'][0]['x'] = 12
    elif mutation == 'provenance':
        private['map_review']['native_witness_sha256'] = 'c'*64
    elif mutation == 'cut':
        private['map_review']['cut_tick'] = 99
    else:
        del private['map_review']
    (root / 'coordinator/T0-state.json').write_text(json.dumps(private), encoding='utf-8')
    with pytest.raises(ValueError):
        seal_original(root, original(tmp_path, state), synthetic=True)
