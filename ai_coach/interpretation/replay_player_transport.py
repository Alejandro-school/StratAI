"""Lossless individual replay transport: initial entity states and sparse changes.

This module changes presentation only. Bindings remain local, source eligibility
belongs to the individual evidence builder, and no model or network is used.
"""
from copy import deepcopy
from hashlib import sha256
import json
import math
import string

VERSION = 'stratai.player_record_deltas@1'
BINDINGS_VERSION = 'stratai.player_transport_bindings@1'
TRANSPORT_RULES = (
    'fields maps short keys to typed leaf paths (string=object, integer=array). '
    'rows preserve global record order: [evidence_id,stream,absolute_tick_or_null,set?,remove?]. '
    'A null row tick inherits the previous global row tick. Each stream starts empty; '
    'set replaces leaf values, remove deletes leaves, and other leaves inherit that streams previous state. '
    'After each patch, clock_fields of that stream equal the row tick, using integer dates only. '
    'Rebuild the leaf tree; native null, false, zero and empty containers are literal and distinct from removal. '
    'Each row shows its E evidence ID explicitly; its number equals the one-based global row number. '
    'R names apply only to source.reference/emission_reference, observation ID/link fields and event IDs. '
    'Their native bindings stay local to code. People, objects, regions, contacts and other literal strings '
    'are never renamed, even if they look like E or R names; reference names are not enemy counts. '
    'packet supplies all other individual input metadata; access, recipient, availability and uncertainty keep their meanings.'
)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(',', ':')).encode('utf-8')


def digest(value):
    return sha256(canonical(value)).hexdigest()


def _flatten(value, path=()):
    if isinstance(value, dict) and value:
        if any(type(key) is not str for key in value): raise ValueError('JSON object keys must be strings')
        for key in sorted(value):
            yield from _flatten(value[key], (*path, key))
    elif isinstance(value, list) and value:
        for index, child in enumerate(value): yield from _flatten(child, (*path, index))
    elif type(value) in (dict, list, str, int, float, bool, type(None)):
        yield path, deepcopy(value)
    else:
        raise ValueError('native JSON values required')


def _inflate(flat):
    tree = {}
    for path, value in flat.items():
        current = tree
        for key in path:
            if 'value' in current: raise ValueError('leaf/parent conflict')
            current = current.setdefault('children', {}).setdefault(key, {})
        if current: raise ValueError('duplicate or conflicting leaf')
        current['value'] = deepcopy(value)
    def build(node):
        if 'value' in node: return node['value']
        children = node.get('children', {})
        if all(type(k) is str for k in children): return {k: build(v) for k, v in children.items()}
        if all(type(k) is int for k in children) and set(children) == set(range(len(children))):
            return [build(children[k]) for k in range(len(children))]
        raise ValueError('mixed object/array or missing array element')
    return build(tree)


def _short(index):
    alphabet = string.ascii_lowercase + string.ascii_uppercase
    result = ''
    while True:
        result = alphabet[index % len(alphabet)] + result
        index = index // len(alphabet) - 1
        if index < 0: return result


def _group(row):
    record = row['record']; kind = row['kind']
    # Stable entities avoid mixing every player's inventory shape in one table.
    keys = ['steam_id', 'observer_id', 'subject_id', 'object_id', 'thrower_id',
            'projectile_id', 'effect_id', 'actor_id', 'victim_id', 'type', 'kind']
    if kind == 'projectiles': keys.append('id')  # object identity, not an observation ID
    identity = [kind, *[[k, row[k]] for k in ('recipient_id', 'access') if k in row],
                *[[k, record[k]] for k in keys if k in record]]
    if isinstance(record.get('observation'), dict) and 'observer_id' in record['observation']:
        identity.append(['event_observer_id', record['observation']['observer_id']])
    return identity


def _is_reference(path, kind):
    if not path or path[0] != 'record': return False
    if len(path) >= 2 and path[-2] == 'source' and path[-1] in ('reference', 'emission_reference'): return True
    if len(path) >= 2 and path[-2] == 'observation_ids' and type(path[-1]) is int: return True
    return path == ('record', 'id') and (kind.endswith('_observation') or kind in ('event', 'self_damage', 'death_context'))


def _rewrite_references(row, transform):
    flat = dict(_flatten(row)); kind = row['kind']
    return _inflate({path: transform(value) if isinstance(value, str) and value and _is_reference(path, kind) else value
                     for path, value in flat.items()})


def pack_player_input(packet):
    """Return model-visible deltas and local reversible bindings, without mutation."""
    if packet.get('schema_id') != 'stratai.player_evidence_input@1' or not isinstance(packet.get('records'), list):
        raise ValueError('individual evidence input required')
    original_hash = digest(packet)
    wire = deepcopy(packet); evidence = {}; seen_evidence = set(); references = {}; reverse_refs = {}
    def reference(value):
        if value not in reverse_refs:
            short = f'R{len(references)+1}'; references[short] = value; reverse_refs[value] = short
        return reverse_refs[value]
    flats = []; groups = []; group_ids = {}; members = []
    for index, original in enumerate(wire['records']):
        eid = original.get('evidence_id'); tick = original.get('observation_tick')
        if (not isinstance(eid, str) or not eid or eid in seen_evidence
                or not isinstance(original.get('kind'), str) or not isinstance(original.get('record'), dict)
                or type(tick) not in (int, float) or not math.isfinite(tick)):
            raise ValueError('unique evidence and dated record required')
        short = f'E{index+1}'; evidence[short] = eid; seen_evidence.add(eid)
        row = _rewrite_references(original, reference); row['evidence_id'] = short
        wire['records'][index] = row
        group = _group(row); key = canonical(group)
        if key not in group_ids:
            group_ids[key] = len(groups); groups.append(group); members.append([])
        sid = group_ids[key]; members[sid].append(index)
        flat = dict(_flatten(row)); del flat[('evidence_id',)]
        flats.append(flat)
    reverse_evidence = {v: k for k, v in evidence.items()}
    if wire.get('last_recorded_clock'):
        try: wire['last_recorded_clock']['evidence_id'] = reverse_evidence[wire['last_recorded_clock']['evidence_id']]
        except KeyError as error: raise ValueError('unknown clock citation') from error
    paths = sorted({path for flat in flats for path in flat}, key=lambda path: canonical(list(path)))
    field_names = {path: _short(index) for index, path in enumerate(paths)}
    fields = {name: list(path) for path, name in field_names.items()}
    streams = []; state = [{} for _ in groups]
    for identity, indices in zip(groups, members):
        clocks = [path for path in paths if path[-1] in ('observation_tick', 'availability_tick', 'tick')
                  and all(path in flats[i] and type(flats[i][path]) is int
                          and flats[i][path] == wire['records'][i]['observation_tick']
                          and type(wire['records'][i]['observation_tick']) is int for i in indices)]
        streams.append({'identity': identity, 'clock_fields': [field_names[p] for p in clocks]})
    rows = []; previous_tick = None
    for index, row in enumerate(wire['records']):
        sid = group_ids[canonical(_group(row))]; tick = row['observation_tick']
        current = {field_names[p]: v for p, v in flats[index].items() if field_names[p] not in streams[sid]['clock_fields']}
        before = state[sid]
        changed = {k: v for k, v in current.items() if k not in before or canonical(v) != canonical(before[k])}
        removed = [k for k in before if k not in current]
        patch = [f'E{index+1}', sid, None if previous_tick is not None and canonical(tick) == canonical(previous_tick) else tick]
        if changed or removed: patch.append(changed)
        if removed: patch.append(removed)
        rows.append(patch); state[sid] = current; previous_tick = tick
    encoded = {'encoding': VERSION, 'rules': TRANSPORT_RULES,
        'packet': {k: v for k, v in wire.items() if k != 'records'},
        'fields': fields, 'streams': streams, 'rows': rows}
    bindings = {'schema_id': BINDINGS_VERSION, 'original_sha256': original_hash, 'wire_sha256': digest(wire),
                'encoded_sha256': digest(encoded), 'evidence_aliases': evidence, 'reference_aliases': references}
    if canonical(unpack_player_input(encoded, bindings)) != canonical(packet):
        raise ValueError('individual delta roundtrip differs')
    return encoded, bindings


def unpack_player_input(encoded, bindings):
    """Reconstruct all records exactly; hashes prove preparation integrity, not authenticity."""
    if (encoded.get('encoding') != VERSION or bindings.get('schema_id') != BINDINGS_VERSION
            or digest(encoded) != bindings['encoded_sha256']):
        raise ValueError('delta transport or preparation integrity differs')
    if any(not isinstance(path, list) or not path or any(type(p) not in (str, int) or type(p) is int and p < 0 for p in path)
           for path in encoded['fields'].values()): raise ValueError('invalid typed field path')
    fields = {name: tuple(path) for name, path in encoded['fields'].items()}
    if len(set(fields.values())) != len(fields): raise ValueError('duplicate field path')
    if ('evidence_id',) in fields.values(): raise ValueError('evidence identity has a dedicated column')
    streams = encoded['streams']; state = [{} for _ in streams]; records = []; previous_tick = None
    for stream in streams:
        clocks = stream['clock_fields']
        if len(set(clocks)) != len(clocks) or any(name not in fields or fields[name][-1] not in
            ('observation_tick', 'availability_tick', 'tick') for name in clocks): raise ValueError('invalid clock field rule')
    for index, row in enumerate(encoded['rows']):
        if not isinstance(row, list) or not 3 <= len(row) <= 5: raise ValueError('invalid delta row')
        eid, sid, date = row[:3]
        if eid != f'E{index+1}': raise ValueError('missing or reordered evidence ID')
        if type(sid) is not int or not 0 <= sid < len(streams): raise ValueError('unknown stream')
        tick = previous_tick if date is None else date
        if type(tick) not in (int, float) or not math.isfinite(tick): raise ValueError('missing row clock')
        changes = row[3] if len(row) >= 4 else {}; removed = row[4] if len(row) == 5 else []
        if not isinstance(changes, dict) or not isinstance(removed, list) or len(set(removed)) != len(removed):
            raise ValueError('invalid or duplicate patch operations')
        if set(changes) & set(removed) or not (set(changes) | set(removed)) <= set(fields):
            raise ValueError('unknown or conflicting patch field')
        current = dict(state[sid])
        for name in removed:
            if name not in current: raise ValueError('cannot remove absent field')
            del current[name]
        current.update(deepcopy(changes)); state[sid] = current
        flat = {fields[name]: value for name, value in current.items()}
        for name in streams[sid]['clock_fields']:
            if name not in fields or name in current or type(tick) is not int:
                raise ValueError('invalid factored date')
            flat[fields[name]] = tick
        result = _inflate(flat); result['evidence_id'] = f'E{index+1}'
        if canonical(result.get('observation_tick')) != canonical(tick): raise ValueError('row clock differs from observation')
        if canonical(_group(result)) != canonical(streams[sid]['identity']): raise ValueError('stream identity differs')
        records.append(result); previous_tick = tick
    wire = deepcopy(encoded['packet']); wire['records'] = records
    if digest(wire) != bindings['wire_sha256']: raise ValueError('wire values differ')
    try:
        for index, row in enumerate(wire['records']):
            restored = _rewrite_references(row, lambda value: bindings['reference_aliases'][value])
            restored['evidence_id'] = bindings['evidence_aliases'][restored['evidence_id']]
            wire['records'][index] = restored
        if wire.get('last_recorded_clock'):
            wire['last_recorded_clock']['evidence_id'] = bindings['evidence_aliases'][wire['last_recorded_clock']['evidence_id']]
    except KeyError as error:
        raise ValueError('unknown citation or source reference') from error
    if digest(wire) != bindings['original_sha256']: raise ValueError('original values differ')
    return wire
