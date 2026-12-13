"""Lossless, independent original rows with shared field paths and constants.

Tables group equal shapes, never merge facts or identities. Each row starts
from explicit constants, without inheriting from another row or API request.
"""
from copy import deepcopy
from collections import defaultdict
from collections import Counter
import json
import math
import re

from ai_coach.interpretation.replay_player_transport import (
    canonical, digest, _flatten, _inflate, _short,
)
from ai_coach.interpretation.replay_player_overview_transport import pack_cells, restore_cells

LEGACY_VERSION = 'stratai.survey_original_tables@1'
LEGACY_RULES = (
    'fields maps short column names to typed leaf paths: string=object key, integer=array index. '
    'Each table is local to its round; rows are [original_E_evidence_id, values aligned with columns...]. '
    'Reconstruct EACH row independently: combine bases[table.base], table.common and its column values, '
    'then rebuild the typed leaf tree and add evidence_id. Constants and columns have disjoint paths. '
    'No row inherits from another row or another request. Null, false, zero, empty arrays and empty objects '
    'are distinct literal values. All people, objects, source references and archive E/R aliases stay unchanged. '
    'packet.units.prepared_evidence_ids gives the original record order for each unit. All selected fields '
    'are present; these complete selected originals do not make pending interiors exhaustive. '
    'Overview/index citations are not original receipt unless also present in a table row.'
)
VERSION = 'stratai.survey_original_tables@2'
RULES = LEGACY_RULES.replace('packet.units.prepared_evidence_ids',
    'packet.units.prepared_evidence_numbers (each n denotes original E<n>)') + (
    ' In v2, same_as maps additional field names to an existing column of the SAME row, with identical values. '
    'numbers contains exact literal floats: only columns listed in number_columns interpret N<index> as numbers[index]; '
    'other strings are literal. Resolve numeric constants before same_as. No rounding or arithmetic scaling. '
    'prepared_evidence_numbers are original E-ID suffixes, not new IDs: 17 means the explicit row E17. '
    'coverage.family_rows columns are [family,available,selected,pending,omission_reasons]. '
    'overview_cells.tables contains kinds,accesses,conditions,field_sets; indexes are zero-based. '
    'Each cell is [from,before,count,record_counts,state_groups,context_groups] and aligns with packet.units. '
    'record_counts are [kind,access,condition,count]. Groups are [player_id,access,condition,first,last,ranges,sample_count]; '
    'context groups use kind_index instead of player_id. Ranges are [field_set,min_max_pairs]. '
    'A point is [E-ID,observed,available,field_set,values], or [E-ID,field_set] when its exact values/dates '
    'come from that original row in this SAME round and packet. Read those named scalar record fields; '
    'never treat a point reference as a new original. All values/fields/conditions are retained.'
)


def _require(value, reason):
    if not value:
        raise ValueError(reason)


def _pack_rows(payload):
    """Preserve full selected originals and round-scoped aliases, without mutation."""
    groups, paths, seen = {}, set(), set()
    for unit in payload['units']:
        records = unit['records']
        _require(unit['prepared_evidence_ids'] == [r['evidence_id'] for r in records],
                 'prepared IDs differ from complete original order')
        for record in records:
            key = unit['round'], record['evidence_id']
            _require(key not in seen, 'duplicate original occurrence in survey')
            seen.add(key)
            flat = dict(_flatten(record))
            eid = flat.pop(('evidence_id',))
            shape = sorted(flat, key=canonical)
            group = canonical([unit['round'], record['kind'], record['access'], shape])
            groups.setdefault(group, {'round': unit['round'], 'rows': []})['rows'].append((eid, flat))
            paths.update(flat)
    names = {path: _short(i) for i, path in enumerate(sorted(paths, key=canonical))}
    tables, base_groups = [], defaultdict(list)
    for group in groups.values():
        rows = group['rows']
        shape = sorted(rows[0][1], key=canonical)
        common = {p: rows[0][1][p] for p in shape
                  if all(canonical(flat[p]) == canonical(rows[0][1][p]) for _, flat in rows[1:])}
        columns = [p for p in shape if p not in common]
        table = {'round': group['round'], 'common': {names[p]: v for p, v in common.items()},
                 'columns': [names[p] for p in columns],
                 'rows': [[eid, *(deepcopy(flat[p]) for p in columns)] for eid, flat in rows]}
        tables.append(table)
        base_groups[canonical([group['round'], rows[0][1][('kind',)],
                               rows[0][1][('access',)]])].append(table)
    bases = []
    for entries in base_groups.values():
        common = {k: v for k, v in entries[0]['common'].items()
                  if all(k in t['common'] and canonical(t['common'][k]) == canonical(v) for t in entries)}
        base_id = len(bases)
        bases.append(deepcopy(common))
        for table in entries:
            table['base'] = base_id
            table['common'] = {k: deepcopy(v) for k, v in table['common'].items() if k not in common}
    packet = deepcopy(payload)
    for unit in packet['units']:
        del unit['records']
    result = {'encoding': LEGACY_VERSION, 'rules': LEGACY_RULES, 'packet': packet,
              'fields': {name: list(path) for path, name in names.items()},
              'bases': bases, 'tables': tables, 'original_sha256': digest(payload)}
    _require(canonical(restore_survey(result)) == canonical(payload), 'original table roundtrip differs')
    return result


def _restore_rows(wire, *, verify_digest=True):
    """Reject missing, duplicate, reordered, changed or unassigned originals."""
    try:
        _require(wire['encoding'] == LEGACY_VERSION and wire['rules'] == LEGACY_RULES, 'survey transport identity differs')
        fields = wire['fields']
        _require(all(isinstance(path, list) and path and all(type(p) is str or type(p) is int and p >= 0
                      for p in path) for path in fields.values()), 'invalid typed field paths')
        paths = {name: tuple(path) for name, path in fields.items()}
        _require(len(set(paths.values())) == len(paths) and ('evidence_id',) not in paths.values(),
                 'duplicate field path or embedded evidence identity')
        originals = {}
        for table in wire['tables']:
            base = table['base']
            _require(type(base) is int and 0 <= base < len(wire['bases']), 'unknown table base')
            defaults, common, columns = wire['bases'][base], table['common'], table['columns']
            _require(not set(defaults) & set(common) and not set(columns) & (set(defaults) | set(common))
                     and len(set(columns)) == len(columns)
                     and (set(defaults) | set(common) | set(columns)) <= set(paths), 'conflicting or unknown fields')
            for row in table['rows']:
                _require(len(row) == 1 + len(columns), 'table row width differs')
                key = table['round'], row[0]
                _require(key not in originals, 'duplicate original table row')
                values = {**deepcopy(defaults), **deepcopy(common), **dict(zip(columns, deepcopy(row[1:])))}
                flat = {paths[name]: value for name, value in values.items()}
                flat[('evidence_id',)] = row[0]
                originals[key] = _inflate(flat)
        result, used = deepcopy(wire['packet']), set()
        for unit in result['units']:
            records = []
            for eid in unit['prepared_evidence_ids']:
                key = unit['round'], eid
                _require(key not in used and key in originals, 'missing or reused original table row')
                used.add(key)
                records.append(originals[key])
            unit['records'] = records
        _require(used == set(originals), 'unassigned original table rows')
        if verify_digest:
            _require(digest(result) == wire['original_sha256'], 'survey original values changed')
        return result
    except (KeyError, TypeError, IndexError) as error:
        raise ValueError('malformed original survey tables') from error


def pack_survey(payload):
    """Share only verified repeated values; keep every independent original."""
    result = _pack_rows(payload)
    result.update(encoding=VERSION, rules=RULES)
    for table in result['tables']:
        groups = defaultdict(list)
        for i, field in enumerate(table['columns']):
            groups[canonical([r[i+1] for r in table['rows']])].append((i, field))
        aliases = {field: group[0][1] for group in groups.values() for _, field in group[1:]}
        keep = [(i, f) for i, f in enumerate(table['columns']) if f not in aliases]
        table['columns'] = [f for _, f in keep]
        table['rows'] = [[r[0], *[r[i+1] for i, _ in keep]] for r in table['rows']]
        if aliases: table['same_as'] = aliases
    counts = Counter(canonical(v) for t in result['tables'] for i in range(len(t['columns']))
        if all(type(r[i+1]) in (int, float) for r in t['rows'])
        for r in t['rows'] if type(v := r[i+1]) is float)
    chosen = sorted(k for k, n in counts.items() if n >= 4 and len(k) >= 12)
    lookup = {key: i for i, key in enumerate(chosen)}
    result['numbers'] = [json.loads(key) for key in chosen]
    for table in result['tables']:
        marked = []
        for i, field in enumerate(table['columns']):
            if not all(type(r[i+1]) in (int, float) for r in table['rows']): continue
            if not any(type(r[i+1]) is float and canonical(r[i+1]) in lookup for r in table['rows']): continue
            marked.append(field)
            for row in table['rows']:
                value = row[i+1]
                if type(value) is float and canonical(value) in lookup:
                    row[i+1] = 'N' + str(lookup[canonical(value)])
        if marked: table['number_columns'] = marked
    units = result['packet']['units']
    for unit in units:
        ids = unit.pop('prepared_evidence_ids')
        _require(all(isinstance(eid, str) and re.fullmatch(r'E[1-9][0-9]*', eid) for eid in ids),
                 'original E aliases required')
        unit['prepared_evidence_numbers'] = [int(eid[1:]) for eid in ids]
        coverage = unit.get('coverage', {})
        families = coverage.get('families')
        if isinstance(families, dict) and all(set(f) == {'available','selected','pending','omission_reasons'}
                                              for f in families.values()):
            coverage['family_rows'] = [[name, f['available'], f['selected'], f['pending'], f['omission_reasons']]
                                       for name, f in families.items()]
            del coverage['families']
    if units and all('overview_cell' in unit for unit in units):
        cells = [unit.pop('overview_cell') for unit in units]
        packed = pack_cells(cells)
        originals = {(u['round'], r['evidence_id']): r for u in payload['units'] for r in u['records']}
        for i, unit in enumerate(units):
            for field, column in [('state_groups', 4), ('context_groups', 5)]:
                for gi, group in enumerate(cells[i][field]):
                    for endpoint, ordinal in [('first', 3), ('last', 4)]:
                        point = group[endpoint]
                        original = originals.get((unit['round'], point['evidence_id']))
                        if original is None: continue
                        expected = {'evidence_id': original['evidence_id'],
                            'observation_tick': original['observation_tick'],
                            'availability_tick': original['availability_tick'],
                            'values': {k: original['record'][k] for k in point['values'] if k in original['record']}}
                        if canonical(expected) == canonical(point):
                            target = packed['cells'][i][column][gi]
                            target[ordinal] = [target[ordinal][0], target[ordinal][3]]
        result['overview_cells'] = packed
    _require(canonical(restore_survey(result)) == canonical(payload), 'v2 original roundtrip differs')
    return result


def restore_survey(wire):
    """Read v1 or expand explicit v2 references before exact original validation."""
    if wire.get('encoding') == LEGACY_VERSION:
        return _restore_rows(wire)
    try:
        _require(wire['encoding'] == VERSION and wire['rules'] == RULES, 'survey transport identity differs')
        plain = deepcopy(wire)
        plain.update(encoding=LEGACY_VERSION, rules=LEGACY_RULES)
        numbers = plain.pop('numbers')
        _require(all(type(n) is float and math.isfinite(n) for n in numbers), 'literal float constants required')
        for table in plain['tables']:
            marked = table.pop('number_columns', [])
            columns = table['columns']
            _require(len(set(marked)) == len(marked) and set(marked) <= set(columns), 'unknown numeric columns')
            for field in marked:
                i = columns.index(field) + 1
                for row in table['rows']:
                    value = row[i]
                    if isinstance(value, str):
                        _require(re.fullmatch(r'N(0|[1-9][0-9]*)', value) is not None, 'invalid numeric constant')
                        index = int(value[1:])
                        _require(index < len(numbers), 'unknown numeric constant')
                        row[i] = numbers[index]
                    else:
                        _require(type(value) in (int, float), 'non-numeric literal in numeric column')
            aliases = table.pop('same_as', {})
            _require(isinstance(aliases, dict), 'same-row aliases must be an object')
            _require(not set(aliases) & (set(columns) | set(table['common']) | set(plain['bases'][table['base']]))
                     and set(aliases) <= set(plain['fields']) and set(aliases.values()) <= set(columns),
                     'invalid or cyclic same-row aliases')
            for field, target in aliases.items():
                i = columns.index(target) + 1
                for row in table['rows']: row.append(deepcopy(row[i]))
                columns.append(field)
        units = plain['packet']['units']
        for unit in units:
            values = unit.pop('prepared_evidence_numbers')
            _require('prepared_evidence_ids' not in unit and all(type(n) is int and n > 0 for n in values)
                     and len(set(values)) == len(values), 'invalid original evidence numbers')
            unit['prepared_evidence_ids'] = ['E' + str(n) for n in values]
            coverage = unit.get('coverage', {})
            if 'family_rows' in coverage:
                rows = coverage.pop('family_rows')
                _require('families' not in coverage and all(len(r) == 5 for r in rows)
                         and len({r[0] for r in rows}) == len(rows), 'invalid coverage family rows')
                coverage['families'] = {r[0]: dict(zip(('available','selected','pending','omission_reasons'), r[1:]))
                                        for r in rows}
        packed_cells = plain.pop('overview_cells', None)
        if packed_cells is not None:
            # Materialize rows once with a temporary digest excluding cells.
            # The final digest below still validates the entire original input.
            prepared_hash = plain['original_sha256']
            records = _restore_rows(plain, verify_digest=False)
            originals = {(u['round'], r['evidence_id']): r for u in records['units'] for r in u['records']}
            def resolve_point(eid, fields, ci):
                row = originals[(units[ci]['round'], eid)]
                _require(len(fields) == len(set(fields)), 'duplicate point fields')
                return {'evidence_id': eid, 'observation_tick': row['observation_tick'],
                        'availability_tick': row['availability_tick'],
                        'values': {key: deepcopy(row['record'][key]) for key in fields}}
            cells = restore_cells(packed_cells, resolve_point)
            _require(len(cells) == len(records['units']), 'cell/unit cardinality differs')
            for unit, cell in zip(records['units'], cells): unit['overview_cell'] = cell
            _require(digest(records) == prepared_hash, 'survey original values changed')
            return records
        return _restore_rows(plain)
    except (KeyError, TypeError, IndexError) as error:
        raise ValueError('malformed v2 original tables') from error


def survey_wire(payload):
    """Use literal JSON when it is smaller, with identical disclosure semantics."""
    tables = pack_survey(payload)
    return tables if len(canonical(tables)) < len(canonical(payload)) else deepcopy(payload)
