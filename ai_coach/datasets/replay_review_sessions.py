"""Local development review delivery, retained originals and staged advancement.

The operator controls the filesystem. Receipts enforce this workflow, not OS
access isolation, verified authorship or independent evaluation.
"""
import argparse
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re
import secrets
import tempfile

from ai_coach.audits.local_source_inventory import _checked
from ai_coach.datasets.replay_review_presentation import review_evidence, render_review, TEMPLATE, SAVE_SCRIPT
from ai_coach.datasets.replay_review_io import ReviewStore, audited
from ai_coach.datasets.replay_review_map import validate_map_review
from ai_coach.economy.candidate_io import validate_output_directory
from ai_coach.spatial.review.build_contextual_review_forms import RADAR_PATH, _canonical, _timestamp
from ai_coach.support.anchors import require

RESPONSE_KEYS = {'delivery_id', 'stage', 'evidence_id', 'interpretation', 'alternatives',
    'evidence', 'limits', 'exposure', 'minutes', 'authored_at'}
STATE_KEYS = {'delivery_id', 'stage', 'evidence_id', 'reviewer_assigned', 'source_t0',
    'history_hashes', 'cut_tick', 'start_tick', 'tick_rate', 'round', 'created_at',
    'training_allowed', 'independent_evaluation', 'html_sha256'}
RECEIPT_KEYS = {'delivery_id', 'stage', 'evidence_id', 'html_sha256', 'original_sha256',
    'original_bytes', 'received_at', 'response_kind', 'authorship_verified',
    'training_allowed', 'independent_evaluation', 'JSON_bytes_read',
    'presentation_bytes_read', 'elapsed_seconds'}


def _hash(value):
    return isinstance(value, str) and re.fullmatch('[a-f0-9]{64}', value) is not None


def _date(value):
    require(isinstance(value, str), 'review timestamp differs')
    require(datetime.fromisoformat(value.replace('Z', '+00:00')).tzinfo is not None,
            'review timestamp must be timezone aware')


def _control(record, stage, *, receipt=False):
    require(isinstance(record, dict), 'review control must be an object')
    keys = RECEIPT_KEYS if receipt else STATE_KEYS | ({'prior_original_sha256'} if stage == 'T1' else set())
    if not receipt and 'map_review' in record:
        keys = keys | {'map_review'}
    require(set(record) == keys and record['stage'] == stage, 'review control fields differ')
    require(isinstance(record['delivery_id'], str)
        and re.fullmatch('review-[a-f0-9]{16}', record['delivery_id']), 'review delivery differs')
    require(_hash(record['evidence_id']) and _hash(record['html_sha256']), 'review control hash differs')
    require(record['training_allowed'] is False and record['independent_evaluation'] is False,
            'review control permissions differ')
    if receipt:
        require(record['authorship_verified'] is False
            and record['response_kind'] in ('human_declaration', 'synthetic_control'), 'review classification differs')
        require(_hash(record['original_sha256']) and type(record['original_bytes']) is int
            and 0 < record['original_bytes'] <= 2 * 1024**2, 'review original reference differs')
        require(all(type(record[key]) is int and 0 <= record[key] <= 8 * 1024**2
            for key in ('JSON_bytes_read', 'presentation_bytes_read')), 'review counters differ')
        require(type(record['elapsed_seconds']) in (int, float) and math.isfinite(record['elapsed_seconds'])
            and 0 <= record['elapsed_seconds'] <= 1800, 'review elapsed time differs')
        _date(record['received_at'])
    else:
        require(record['reviewer_assigned'] is False, 'review assignment differs')
        require(isinstance(record['source_t0'], dict) and record['source_t0'].get('read_status') == 'read'
            and _hash(record['source_t0'].get('sha256')), 'review source reference differs')
        require(isinstance(record['history_hashes'], list) and record['history_hashes']
            and all(_hash(value) for value in record['history_hashes']), 'review history hashes differ')
        require(all(type(record[key]) is int for key in ('start_tick', 'cut_tick', 'round'))
            and 0 <= record['start_tick'] <= record['cut_tick'] and record['round'] > 0,
            'review frontier differs')
        require(type(record['tick_rate']) in (int, float) and math.isfinite(record['tick_rate'])
            and record['tick_rate'] > 0, 'review tick rate differs')
        if stage == 'T1':
            require(_hash(record['prior_original_sha256']), 'prior original hash differs')
        _date(record['created_at'])
        if 'map_review' in record:
            _map(record['map_review'], record)


def _map(record, state, evidence=None):
    return validate_map_review(record, source_hash=state['source_t0']['sha256'],
        start_tick=state['start_tick'], cut_tick=state['cut_tick'], tick_rate=state['tick_rate'],
        round_number=state['round'], evidence=evidence)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _root(path):
    root = _checked(Path(path).absolute())
    require(root.is_dir() and root != Path(tempfile.gettempdir()).resolve()
        and root.is_relative_to(Path(tempfile.gettempdir()).resolve()), 'review root must be dedicated TEMP')
    return root


def _history(evidence):
    return [_sha(_canonical(s['facts'])) for s in evidence['samples']]


def _stage(root, stage, io):
    require(stage in ('T0', 'T1'), 'unknown review stage')
    state, _ = io.load(root / f'coordinator/{stage}-state.json')
    _control(state, stage)
    html = root / f'{stage}/review.html'
    raw = io.raw(html, {'sha256': state['html_sha256']}, 4 * 1024**2)
    embedded = re.findall(rb'id="review-packet">(.*?)</script>', raw, re.S)
    require(len(embedded) == 1, 'review presentation packet missing or ambiguous')
    presented = json.loads(embedded[0])
    require(all(presented[key] == state[key] for key in ('delivery_id', 'stage', 'evidence_id')),
        'retained presentation binding changed')
    require(presented.get('map_review') == state.get('map_review'), 'retained map annotation changed')
    require(state['stage'] == stage, 'review stage binding differs')
    return state


def _write_stage(store, state, evidence, io, previous=None):
    root = store.root
    stage = state['stage']
    require(not (root / stage).exists(), 'retain previous review stage')
    template = io.raw(TEMPLATE, maximum=256 * 1024).decode('utf-8')
    radar = io.raw(RADAR_PATH, maximum=4 * 1024**2)
    save_script = io.raw(SAVE_SCRIPT, maximum=64 * 1024)
    html = render_review(evidence, delivery_id=state['delivery_id'], stage=stage,
        evidence_id=state['evidence_id'], template=template, radar=radar, save_script=save_script,
        previous=previous, map_review=state.get('map_review'))
    store.mkdir(stage)
    store.write(f'{stage}/review.html', html)
    store.write(f'{stage}/save.js', save_script)
    state['html_sha256'] = _sha(html)
    store.write(f'coordinator/{stage}-state.json', _canonical(state))


@audited
def start_review(source, expected_hash, output, *, map_source=None, map_hash=None, io):
    output = validate_output_directory(Path(output))  # Before any source body.
    store = ReviewStore(output)
    require((map_source is None) == (map_hash is None), 'map annotation requires source and hash')
    packet, ref = io.load(Path(source), expected_hash)
    require(packet.get('schema_id') not in ('stratai.replay_context_input@10','stratai.replay_context_input@11') or map_source is None,
        'available knowledge review forbids legacy killfeed-only native map aids')
    evidence = review_evidence(packet)
    state = {'delivery_id': 'review-' + secrets.token_hex(8), 'stage': 'T0',
        'evidence_id': _sha(_canonical(evidence)), 'reviewer_assigned': False,
        'source_t0': {'path': str(Path(source).absolute()), **ref},
        'history_hashes': _history(evidence), 'cut_tick': packet['cut_tick'],
        'start_tick': packet['start_tick'], 'tick_rate': packet['tick_rate'],
        'round': packet['views'][-1]['round'], 'created_at': _timestamp(None),
        'training_allowed': False, 'independent_evaluation': False}
    if map_source is not None:
        annotation, _ = io.load(Path(map_source), map_hash)
        require(annotation.get('cut_tick') == state['cut_tick'], 'initial map frontier differs')
        state['map_review'] = _map(annotation, state, evidence)
    store.mkdir('coordinator')
    _write_stage(store, state, evidence, io)
    return {**state, **io.audit()}


def _response(record, state, stage):
    keys = RESPONSE_KEYS | ({'prior_original_sha256'} if stage == 'T1' else set())
    require(set(record) == keys, 'review response fields differ')
    require(all(record[k] == state[k] for k in ('delivery_id', 'stage', 'evidence_id')),
            'review response binding differs')
    for key in ('interpretation', 'evidence', 'limits', 'authored_at'):
        require(isinstance(record[key], str) and 0 < len(record[key].strip()) <= 16000,
                'review response text missing or oversized')
    require(isinstance(record['alternatives'], str) and len(record['alternatives']) <= 16000,
            'review alternatives differ')
    require(record['exposure'] in ('unknown', 'previously_exposed', 'no_recall'), 'review exposure differs')
    minutes = record['minutes']
    require(type(minutes) in (float, int) and math.isfinite(minutes) and 0 <= minutes <= 1440,
            'review duration differs')
    authored = datetime.fromisoformat(record['authored_at'].replace('Z', '+00:00'))
    require(authored.tzinfo is not None, 'review authored date must be timezone aware')
    if stage == 'T1':
        require(record['prior_original_sha256'] == state['prior_original_sha256'], 'prior original binding differs')


@audited
def seal_original(root, response, *, stage='T0', synthetic=False, io):
    root = _root(root)
    store = ReviewStore(root)
    state = _stage(root, stage, io)
    if stage == 'T1':
        prior_state = _stage(root, 'T0', io)
        _, prior_receipt = _retained_original(root, prior_state, io)
        require(prior_receipt['original_sha256'] == state['prior_original_sha256'], 'prior receipt changed')
        synthetic = synthetic or prior_receipt['response_kind'] == 'synthetic_control'
    original_path, receipt_path = (root / f'coordinator/{stage}-{name}.json' for name in ('original', 'receipt'))
    require(not original_path.exists() and not receipt_path.exists(), 'retain previous original')
    record, ref = io.load(Path(response))
    _response(record, state, stage)
    raw = io.raw(Path(response), ref)
    store.write(f'coordinator/{stage}-original.json', raw)
    receipt = {'delivery_id': state['delivery_id'], 'stage': stage, 'evidence_id': state['evidence_id'],
        'html_sha256': state['html_sha256'], 'original_sha256': _sha(raw), 'original_bytes': len(raw),
        'received_at': _timestamp(None), 'response_kind': 'synthetic_control' if synthetic else 'human_declaration',
        'authorship_verified': False, 'training_allowed': False, 'independent_evaluation': False,
        **io.audit()}
    store.write(f'coordinator/{stage}-receipt.json', _canonical(receipt))
    return receipt


def _retained_original(root, state, io):
    receipt, _ = io.load(root / 'coordinator/T0-receipt.json')
    _control(receipt, 'T0', receipt=True)
    require(all(receipt[k] == state[k] for k in ('delivery_id', 'stage', 'evidence_id', 'html_sha256')),
            'review receipt binding differs')
    previous, original_ref = io.load(root / 'coordinator/T0-original.json', receipt['original_sha256'])
    require(original_ref['bytes'] == receipt['original_bytes'], 'retained original size differs')
    _response(previous, state, 'T0')
    return previous, receipt


@audited
def advance_review(root, source, expected_hash, *, io):
    root = _root(root)
    store = ReviewStore(root)
    require(not (root / 'T1').exists(), 'retain previous later stage')
    state = _stage(root, 'T0', io)
    previous, receipt = _retained_original(root, state, io)
    packet, _ = io.load(Path(source), expected_hash)
    evidence = review_evidence(packet)
    require(packet['start_tick'] == state['start_tick'] and packet['tick_rate'] == state['tick_rate']
        and packet['views'][-1]['round'] == state['round']
        and state['cut_tick'] < packet['cut_tick'] <= state['cut_tick'] + 10 * state['tick_rate'],
            'later review frontier differs')
    require(packet['views'][-1]['frame']['round_context']['phase'] != 'ended', 'terminal review forbidden')
    hashes = _history(evidence)
    require(hashes[:len(state['history_hashes'])] == state['history_hashes'], 'review shared history changed')
    if 'map_review' in state:
        # Carry exactly the already exposed T0 annotation; no later native data.
        _map(state['map_review'], {**state, 'cut_tick': packet['cut_tick']}, evidence)
    next_state = {**state, 'stage': 'T1', 'cut_tick': packet['cut_tick'], 'history_hashes': hashes,
        'evidence_id': _sha(_canonical(evidence)), 'prior_original_sha256': receipt['original_sha256']}
    _write_stage(store, next_state, evidence, io,
        {'response': previous, 'sha256': receipt['original_sha256'], 'received_at': receipt['received_at']})
    return {**next_state, **io.audit()}


def main():
    parser = argparse.ArgumentParser(description='Local development review, without a model')
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('start', 'advance'):
        item = commands.add_parser(name)
        item.add_argument('--input', type=Path, required=True)
        item.add_argument('--sha256', required=True)
        item.add_argument('--output' if name == 'start' else '--root', type=Path, required=True)
        if name == 'start':
            item.add_argument('--map-review', type=Path)
            item.add_argument('--map-sha256')
    item = commands.add_parser('seal')
    item.add_argument('--root', type=Path, required=True)
    item.add_argument('--response', type=Path, required=True)
    item.add_argument('--stage', choices=('T0', 'T1'), default='T0')
    item.add_argument('--synthetic', action='store_true')
    args = parser.parse_args()
    try:
        if args.command == 'start':
            result = start_review(args.input, args.sha256, args.output,
                map_source=args.map_review, map_hash=args.map_sha256)
        elif args.command == 'advance':
            result = advance_review(args.root, args.input, args.sha256)
        else:
            result = seal_original(args.root, args.response, stage=args.stage, synthetic=args.synthetic)
    except Exception as error:
        print(json.dumps({'ok': False, 'error_type': type(error).__name__, **getattr(error, 'review_audit', {})}))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
