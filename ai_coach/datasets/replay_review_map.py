"""Strict, separate native map annotations; protected facts remain unchanged."""
import math
import re

from ai_coach.support.anchors import require

MAP_KEYS = {'schema_id', 'input_sha256', 'native_witness_sha256', 'round',
    'start_tick', 'cut_tick', 'tick_rate', 'origins'}
ORIGIN_KEYS = {'event_reference', 'tick', 'killer_id', 'victim_id', 'x', 'y'}


def validate_map_review(record, *, source_hash, start_tick, cut_tick, tick_rate, round_number, evidence=None):
    require(isinstance(record, dict) and set(record) == MAP_KEYS
        and record['schema_id'] == 'stratai.replay_review_map@1', 'map annotation fields differ')
    require(record['input_sha256'] == source_hash
        and isinstance(record['native_witness_sha256'], str)
        and re.fullmatch('[a-f0-9]{64}', record['native_witness_sha256']), 'map annotation source differs')
    require(type(record['round']) is int and record['round'] == round_number
        and type(record['start_tick']) is int and record['start_tick'] == start_tick
        and type(record['cut_tick']) is int and start_tick <= record['cut_tick'] <= cut_tick
        and type(record['tick_rate']) in (int, float) and record['tick_rate'] == tick_rate,
        'map annotation frontier differs')
    origins = record['origins']
    require(isinstance(origins, list) and len(origins) <= 256, 'map origin count differs')
    seen = set()
    for origin in origins:
        require(isinstance(origin, dict) and set(origin) == ORIGIN_KEYS, 'map origin fields differ')
        reference = origin['event_reference']
        require(isinstance(reference, str) and re.fullmatch(r'combat-r\d+-e\d+-\d+', reference)
            and reference not in seen, 'map origin reference differs')
        seen.add(reference)
        require(type(origin['tick']) is int and start_tick <= origin['tick'] <= record['cut_tick']
            and all(isinstance(origin[k], str) and re.fullmatch(r'(?:[1-9]|10)', origin[k])
                for k in ('killer_id', 'victim_id'))
            and all(type(origin[k]) in (int, float) and math.isfinite(origin[k]) for k in ('x', 'y')),
            'map origin values differ')
        if evidence is not None:
            matches = [e for e in evidence['events'] if e['key'] == 'kill'
                and e['value']['source']['reference'] == reference]
            require(len(matches) == 1 and all(matches[0]['value'][k] == origin[k]
                for k in ('tick', 'killer_id', 'victim_id')), 'map origin kill binding differs')
    return record
