"""Deterministic whole-round factual survey; no tactical labels or model calls.

Every existing ten-second overview cell remains in the inventory. Complete
originals are selected without changing their archive-scoped E/R aliases. A
survey is a partial factual representation, never proof of tactical review.
"""
from collections import Counter, defaultdict
from copy import deepcopy
import math

from ai_coach.interpretation.replay_player_match import check_archive
from ai_coach.interpretation.replay_player_evidence import ADMITTED_ACCESS
from ai_coach.interpretation.replay_player_overview import build_overview
from ai_coach.interpretation.replay_player_transport import canonical, _rewrite_references
from .context import _family, _source_key
from .survey_transport import survey_wire

ROUND_SCHEMA = 'stratai.player_round_survey@1'
BATCH_SCHEMA = 'stratai.player_survey_batch@1'
PLAN_SCHEMA = 'stratai.player_survey_plan@1'
MAX_BATCH_BYTES = 524288
SCREENING_BATCH_BYTES = 524288
MAX_ROUNDS_PER_BATCH = 4
MAX_AGGREGATE_BYTES = 32768
RULES = (
    'Retrospective screening only; not a fresh causal judgment. Ten-second cells are technical inventory, '
    'not tactical decisions or reaction windows. First/last state samples and ranges do not reconstruct a route. '
    'Every own action and received-damage original is selected. Other streams retain at least their boundaries '
    'per cell, subject to aggregate deferral. Additional samples cover changes of carrier, objective state, '
    'recorded areas and relative movement within the team. Proximity does not establish support. '
    'Complete selected rows retain archive-scoped E/R aliases, sources, dates, access and conditions. '
    'Omitted interiors and deferred aggregates remain available in the original archive and are explicitly pending. '
    'Prepared originals are not confirmed model receipt, human perception or exhaustive tactical review. '
    'All parts of a split unit are needed to cover its selected originals. An empty cell means no indexed originals, '
    'not that the player had no information or no decision.'
)


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _date(index, rows):
    row = rows[index]
    return row['availability_tick'], row['observation_tick'], index


def _coverage(rows, available, selected, aggregate_deferred=()):
    selected, deferred = set(selected), set(aggregate_deferred)
    families = defaultdict(lambda: {'available': 0, 'selected': 0, 'pending': 0, 'omission_reasons': Counter()})
    pending = []
    for index in available:
        row = rows[index]
        family = families[_family(row)]
        family['available'] += 1
        if index in selected:
            family['selected'] += 1
        else:
            family['pending'] += 1
            reason = ('aggregate_deferred_to_observations' if index in deferred
                      else 'interior_source_sample_not_selected')
            family['omission_reasons'][reason] += 1
            pending.append(f'E{index+1}')
    return {'available_records': len(available), 'selected_records': len(selected),
        'pending_records': len(available)-len(selected),
        'families': {name: {**value, 'omission_reasons': dict(value['omission_reasons'])}
                     for name, value in sorted(families.items())},
        'pending_evidence_ids_sample': pending[:8], 'pending_sample_is_exhaustive': len(pending) <= 8,
        'pending_records_are_not_absent_player_knowledge': True,
        'exhaustive_review_verified': False, 'tactical_quality_approved': False}


# Sampling tolerances in replay coordinates, not tactical support distances.
# Coarser sampling for distant pairs limits repeated rows across the map.
_MIN_OFFSET_CHANGE = 64
_OFFSET_FRACTION = 0.5


def _area(row):
    area = row['record'].get('last_nav_area')
    if not isinstance(area, dict):
        return None
    observed, available = area.get('observation_tick'), area.get('availability_tick')
    if (type(observed) in (int, float) and type(available) in (int, float)
            and observed <= available <= row['availability_tick']):
        return area.get('name')
    return None


def _position(record):
    point = tuple(record.get(axis) for axis in ('x', 'y', 'z'))
    if all(type(value) in (int, float) and math.isfinite(value) for value in point):
        return point
    return None


def _transition_samples(groups, rows, target_label, side):
    """Select additional originals within a cell, without annotating or rewriting them."""
    selected = set()
    own = {}
    allies = []
    for ordered in groups:
        first = rows[ordered[0]]
        if first['kind'] == 'bomb':
            previous = None
            for index in ordered:
                record = rows[index]['record']
                current = (record.get('state'), record.get('carrier_id'))
                if current != previous:
                    selected.add(index)
                previous = current
            continue
        if first['kind'] != 'player_state':
            continue
        is_self = first['record']['steam_id'] == target_label
        if first['access'] != ('self_state' if is_self else 'team_context_conditional'):
            continue
        track = {}
        previous_area = None
        for index in ordered:
            row = rows[index]
            record = row['record']
            if record.get('team') != side or record.get('alive') is not True:
                continue
            area = _area(row)
            # Missing areas provide no evidence of a crossing. Keep the first
            # dated area after an unknown start, or a change since the last known one.
            if area:
                if index != ordered[0] and area != previous_area:
                    selected.add(index)
                previous_area = area
            stamp = (row['availability_tick'], row['observation_tick'])
            track[stamp] = index
        if is_self:
            own.update(track)
        else:
            allies.append(track)

    # Compare only simultaneous observations. A teammate's area change
    # retains the recipient at the same time, not every other teammate.
    area_changes = selected.copy()
    for track in allies:
        anchor = None
        for stamp, index in track.items():
            target = own.get(stamp)
            if target is None:
                anchor = None
                continue
            changed = target in area_changes or index in area_changes
            if changed:
                selected.update((target, index))
            here = _position(rows[target]['record'])
            there = _position(rows[index]['record'])
            if here is None or there is None:
                anchor = None
                continue
            offset = tuple(b - a for a, b in zip(here, there))
            if anchor is None or changed:
                anchor = offset
            elif math.dist(offset, anchor) >= max(_MIN_OFFSET_CHANGE, _OFFSET_FRACTION * math.hypot(*anchor)):
                selected.update((target, index))
                anchor = offset
    return selected


def build_survey(archive):
    """Select full original rows over every cell of an admitted discovery archive."""
    check_archive(archive)
    packet = archive['context']['model_input']
    _require(packet.get('purpose') == 'discovery' and archive['cut_tick'] == archive['end_tick'],
             'complete discovery archive required for survey')
    rows = packet['records']
    for row in rows:
        dates = [row.get(key) for key in ('observation_tick', 'availability_tick')]
        _require(row['recipient_id'] == archive['target_label'] and row['access'] in ADMITTED_ACCESS
                 and all(type(tick) in (int, float) and math.isfinite(tick) for tick in dates)
                 and dates[0] <= dates[1] <= archive['cut_tick'], 'survey row outside admitted causal source')
    overview = build_overview(archive, bin_seconds=10)
    metadata = {key: deepcopy(overview[key]) for key in (
        'source_alias', 'round', 'cut_tick', 'archive_ref', 'participant_ref', 'target_label',
        'side', 'tick_rate', 'person_bindings', 'map_reference', 'source_policies', 'target_life',
        'round_start_tick', 'bin_seconds', 'interval_semantics')}
    metadata.update(source_sha256=archive['source_sha256'], reference_scope=f"{archive['source_alias']}:r{archive['round']}",
        rules=RULES, temporal_bins_are_not_tactical_windows=True,
        exposure_status='prepared_not_confirmed', human_perception_confirmed=False)
    reverse = {native: short for short, native in archive['wire_bindings']['reference_aliases'].items()}
    def original(index):
        try:
            value = _rewrite_references(rows[index], lambda ref: reverse[ref])
        except KeyError as error:
            raise ValueError('original reference missing from archive aliases') from error
        value['evidence_id'] = f'E{index+1}'
        return value
    cells = overview['cells']
    metadata.update(survey_from_tick=cells[0]['from_tick'], survey_before_tick=cells[-1]['before_tick'])
    buckets = [[] for _ in cells]
    first = cells[0]['from_tick']
    width = int(packet['tick_rate'] * 10)
    for index, row in enumerate(rows):
        ordinal = int((row['availability_tick']-first)//width)
        _require(0 <= ordinal < len(cells), 'original outside complete overview inventory')
        buckets[ordinal].append(index)
    units, total_selected, total_deferred = [], set(), set()
    for cell, available in zip(cells, buckets, strict=True):
        _require(cell['record_count'] == len(available), 'overview and original inventory disagree')
        selected, groups = set(), defaultdict(list)
        for index in available:
            row = rows[index]
            if row['access'] == 'self_action' or row['kind'] == 'self_damage':
                selected.add(index)
            else:
                # Conditions are distinct even when a source/entity/access key
                # otherwise matches. Do not merge two conditional knowledge paths.
                groups[(_source_key(row), canonical(row['condition']))].append(index)
        for group in groups.values():
            group.sort(key=lambda index: _date(index, rows))
            selected.update((group[0], group[-1]))
        selected.update(_transition_samples(groups.values(), rows, archive['target_label'], packet['side']))
        originals = {index: original(index) for index in selected}
        observed_families = {(_family(rows[index]), rows[index]['access'], canonical(rows[index]['condition']))
            for index in selected if rows[index]['kind'].endswith('_observation')}
        deferred = set()
        for index in selected:
            row = rows[index]
            key = (_family(row), row['access'], canonical(row['condition']))
            if (row['kind'].rsplit('_', 1)[-1] in {'contacts', 'objects', 'segments', 'estimates'}
                    and key in observed_families and len(canonical(originals[index])) > MAX_AGGREGATE_BYTES
                    and row['access'] != 'self_action' and row['kind'] != 'self_damage'):
                deferred.add(index)
        selected -= deferred
        ordered = sorted(selected, key=lambda index: _date(index, rows))
        total_selected.update(selected)
        total_deferred.update(deferred)
        unit_id = f"r{archive['round']}:{cell['from_tick']}:{cell['before_tick']}"
        units.append({'unit_id': unit_id, 'round': archive['round'],
            'from_tick': cell['from_tick'], 'before_tick': cell['before_tick'],
            'overview_cell': deepcopy(cell), 'records': [originals[index] for index in ordered],
            'prepared_evidence_ids': [f'E{index+1}' for index in ordered],
            'coverage': _coverage(rows, available, selected, deferred),
            'status': 'empty' if not available else 'complete' if len(selected) == len(available) else 'partial'})
    return {'schema_id': ROUND_SCHEMA, 'metadata': metadata, 'units': units,
        'coverage': _coverage(rows, list(range(len(rows))), total_selected, total_deferred),
        'status': 'complete' if len(total_selected) == len(rows) else 'partial'}


def restore_survey_records(survey, archive):
    """Validate the complete survey and restore selected native originals exactly."""
    expected = build_survey(archive)
    _require(canonical(survey) == canonical(expected), 'survey differs from its admitted original source')
    aliases = archive['wire_bindings']['reference_aliases']
    evidence = archive['wire_bindings']['evidence_aliases']
    rows = archive['context']['model_input']['records']
    restored = []
    for unit in survey['units']:
        for original in unit['records']:
            eid = original['evidence_id']
            try:
                value = _rewrite_references(original, lambda ref: aliases[ref])
                value['evidence_id'] = evidence[eid]
                native = rows[int(eid[1:])-1]
            except (KeyError, ValueError, IndexError) as error:
                raise ValueError('survey alias does not resolve to its original') from error
            _require(canonical(value) == canonical(native), 'survey original was changed or renumbered')
            restored.append(value)
    return restored


def _payload(metadata, units):
    return {'schema_id': BATCH_SCHEMA, 'purpose': 'retrospective_survey', 'rules': RULES,
            'exposure_status': 'prepared_not_confirmed', 'round_metadata': metadata, 'units': units}


def _part(unit, records, index, count):
    return {**{key: deepcopy(value) for key, value in unit.items()
               if key not in ('records', 'prepared_evidence_ids')},
        'unit_key': f"{unit['unit_id']}:p{index}", 'part_index': index, 'part_count': count,
        'coverage_scope': 'whole_unit_before_transport_split',
        'part_selected_records': len(records), 'records': records,
        'prepared_evidence_ids': [row['evidence_id'] for row in records]}


def _transport(payload, encode):
    return survey_wire(payload) if encode else payload


def _split_unit(unit, metadata, cap, encode=False):
    records = unit['records']
    whole = _part(unit, records, 1, 1)
    if len(canonical(_transport(_payload([metadata], [whole]), encode))) <= cap:
        return [whole], None
    # Full metadata and the original overview cell are preserved in each part.
    # Reserve a conservative digit width so final part_count cannot break fit.
    maximum_parts = max(1, len(records))
    empty = _part(unit, [], maximum_parts, maximum_parts)
    size = len(canonical(_transport(_payload([metadata], [empty]), encode)))
    if size > cap:
        return [], {'unit_id': unit['unit_id'], 'round': unit['round'],
                    'reason': 'unit_metadata_exceeds_batch_cap', 'required_bytes': size}
    groups, current = [], []
    for record in records:
        candidate = _part(unit, [*current, record], len(groups)+1, maximum_parts)
        size = len(canonical(_transport(_payload([metadata], [candidate]), encode)))
        if size <= cap:
            current.append(record)
            continue
        if current:
            groups.append(current)
            current = []
        candidate = _part(unit, [record], len(groups)+1, maximum_parts)
        size = len(canonical(_transport(_payload([metadata], [candidate]), encode)))
        if size > cap:
            return [], {'unit_id': unit['unit_id'], 'round': unit['round'],
                'reason': 'single_original_exceeds_batch_cap', 'evidence_id': record['evidence_id'],
                'required_bytes': size}
        current = [record]
    if current:
        groups.append(current)
    parts = [_part(unit, group, ordinal, len(groups)) for ordinal, group in enumerate(groups, 1)]
    _require(parts and all(len(canonical(_transport(_payload([metadata], [part]), encode))) <= cap for part in parts),
             'split survey unit cannot fit without field loss')
    return parts, None


def build_survey_plan(store, *, max_batch_bytes=MAX_BATCH_BYTES, max_rounds_per_batch=MAX_ROUNDS_PER_BATCH,
                      on_round=None, encode=False):
    """Chronological bounded batches. Tuple exposure keys are local, never wire JSON."""
    _require(type(max_batch_bytes) is int and 8192 <= max_batch_bytes <= 8*1024**2,
             'bounded survey byte cap required')
    _require(type(max_rounds_per_batch) is int and 1 <= max_rounds_per_batch <= MAX_ROUNDS_PER_BATCH,
             'one to four rounds per survey batch required')
    numbers = list(store.round_numbers)
    _require(numbers and numbers == sorted(set(numbers)) and all(type(n) is int and n > 0 for n in numbers),
             'ordered distinct survey rounds required')
    batches, rounds, unit_ids, blocked = [], [], [], []
    current_units, current_metadata = [], {}
    def flush():
        nonlocal current_units, current_metadata
        if not current_units:
            return
        payload = _payload(list(current_metadata.values()), current_units)
        wire = _transport(payload, encode)
        size = len(canonical(wire))
        _require(size <= max_batch_bytes, 'survey batch exceeds byte cap')
        exposure = {(unit['round'], eid): current_metadata[unit['round']]['archive_ref']
                    for unit in current_units for eid in unit['prepared_evidence_ids']}
        batches.append({'id': f'S{len(batches)+1:02}', 'payload': payload, 'units': current_units,
            'round_numbers': list(current_metadata), 'prepared_exposure': exposure,
            'payload_bytes': len(canonical(payload))})
        if encode:
            batches[-1].update(wire_payload=wire, wire_payload_bytes=size)
        current_units, current_metadata = [], {}
    for number in numbers:
        if hasattr(store, 'assert_public_views'):
            store.assert_public_views()
        archive = store.load(number)
        _require(archive['round'] == number and archive['source_alias'] == store.source_alias
                 and archive['participant_ref'] == store.participant_ref, 'survey match identity differs')
        packet = build_survey(archive)
        if on_round is not None:
            on_round(archive, packet)
        metadata = packet['metadata']
        rounds.append({'round': number, 'metadata': metadata, 'coverage': packet['coverage'],
                       'unit_count': len(packet['units'])})
        for unit in packet['units']:
            unit_ids.append(unit['unit_id'])
            parts, reason = _split_unit(unit, metadata, max_batch_bytes, encode)
            if reason:
                blocked.append(reason)
                continue
            for part in parts:
                proposed_metadata = {**current_metadata, number: metadata}
                proposed = _payload(list(proposed_metadata.values()), [*current_units, part])
                if (len(proposed_metadata) > max_rounds_per_batch
                        or len(canonical(_transport(proposed, encode))) > max_batch_bytes):
                    flush()
                current_metadata[number] = metadata
                current_units.append(part)
    flush()
    prepared = set().union(*(set(batch['prepared_exposure']) for batch in batches)) if batches else set()
    available = sum(item['coverage']['available_records'] for item in rounds)
    return {'schema_id': PLAN_SCHEMA, 'status': 'blocked' if blocked else 'prepared',
        'source_alias': store.source_alias, 'participant_ref': store.participant_ref,
        'max_batch_bytes': max_batch_bytes, 'max_rounds_per_batch': max_rounds_per_batch,
        'rounds': rounds, 'unit_ids': unit_ids, 'blocked_units': blocked, 'batches': batches,
        'coverage': {'rounds': len(numbers), 'units': len(unit_ids),
            'parts_prepared': sum(len(batch['units']) for batch in batches), 'blocked_units': len(blocked),
            'available_records': available, 'selected_records': sum(item['coverage']['selected_records'] for item in rounds),
            'prepared_records': len(prepared), 'pending_records': available-len(prepared),
            'exhaustive_review_verified': False, 'tactical_quality_approved': False,
            'exposure_status': 'prepared_not_confirmed'}}


def build_screening_plan(store, *, on_round=None):
    """Default model plan: exact independent tables, with native counts pending."""
    return build_survey_plan(store, max_batch_bytes=SCREENING_BATCH_BYTES, encode=True,
                             on_round=on_round)
