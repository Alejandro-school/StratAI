"""Collect the pinned B3 deficit scope; no parsing, model calls or split allocation."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import time

from ai_coach.audits import canonical_metadata, identity_metadata
from ai_coach.audits.local_source_inventory import WORKSPACE, _checked, _identity, _open_regular, _output_directory
from ai_coach.audits.source_metadata_dossier import (
    MATCH, SHA, Limits, MetadataReader, _fact, _local_absolute, _relative, _source_failure, _write_new,
)

SUFFIX = {'participants': 'canonical/core/participants.json', 'match_metadata': 'canonical/core/match_metadata.json',
          'root_manifest': 'manifest.json', 'canonical_manifest': 'canonical/manifest.json'}
HISTORY = {'H001': 'outputs/stratai-interpretation-audit-20261017/smoke-summary.json',
           'H002': 'outputs/stratai-interpretation-audit-20261017/final-smoke-summary.json'}
ROLES = {'demo': 16, 'participants': 31, 'match_metadata': 31, 'root_manifest': 2,
         'canonical_manifest': 2, 'exposure_summary': 2}


def _authorize(scope, local, source):
    if scope.get('scope_format') != 'stratai.b3_deficit_scope@1' or _local_absolute(local['source_root']) != source:
        raise ValueError('scope/root mismatch')
    reference = local['W01_reference']
    if (reference.get('case') != 'W01' or not isinstance(reference.get('input_sha256'), str)
            or not SHA.fullmatch(reference['input_sha256'])):
        raise ValueError('pinned W01 input hash required')
    components = {row['alias']: row for row in scope['base_components']}
    expected_ids = {f'C{n:03d}' for n in range(1, 32)}
    if len(scope['base_components']) != 31 or set(components) != expected_ids or set(local['expected_matches']) != expected_ids:
        raise ValueError('frozen31 component population required')
    for value in local['expected_matches'].values():
        if (not isinstance(value.get('match_id'), str) or not MATCH.fullmatch(value['match_id'])
                or not isinstance(value.get('demo_sha256'), str) or not SHA.fullmatch(value['demo_sha256'])):
            raise ValueError('explicit match and non-null demo SHA required')
    if len({value['match_id'] for value in local['expected_matches'].values()}) != 31:
        raise ValueError('duplicate explicit identity across components')
    members = set()
    for component in components.values():
        family = component['members']
        if not family or len(set(family)) != len(family) or members.intersection(family):
            raise ValueError('overlapping component families')
        members.update(family)
    inherited = scope['inherited_demo_anchors']
    if len(inherited) != 15 or {a['component'] for a in inherited} != {f'C{n:03d}' for n in range(1, 16)}:
        raise ValueError('fifteen inherited anchors required')
    for anchor in inherited:
        if anchor['sha256'] != local['expected_matches'][anchor['component']]['demo_sha256']:
            raise ValueError('inherited hash conflict')
    rows, private = scope['targets'], local['targets']
    if (len(rows) != 84 or len(private) != 84 or Counter(r['role'] for r in rows) != ROLES
            or len({r['alias'] for r in rows}) != 84):
        raise ValueError('closed84 targets required')
    paths, targets = set(), []
    for public, locked in zip(rows, private):
        if {k: v for k, v in locked.items() if k != 'path'} != public:
            raise ValueError('public/private scope mismatch')
        relative = _relative(locked['path']).as_posix()
        role, component, alias = (public[k] for k in ('role', 'component', 'alias'))
        if role == 'exposure_summary':
            if component is not None or public['root'] != 'workspace' or HISTORY.get(alias) != relative:
                raise ValueError('unlisted historical source')
        else:
            if component not in components or public['root'] != 'corpus': raise ValueError('component/root mismatch')
            n = int(component[1:])
            match = local['expected_matches'][component]
            prefix = {'demo': 'D', 'participants': 'T', 'match_metadata': 'Q', 'root_manifest': 'R', 'canonical_manifest': 'K'}[role]
            if alias != f'{prefix}{n:03d}': raise ValueError('role alias mismatch')
            if role == 'demo':
                if n < 16 or not relative.endswith('/' + match['match_id'] + '.dem') or public['expected_sha256'] != match['demo_sha256']:
                    raise ValueError('binary outside proposed scope')
            elif not relative.endswith('/' + match['match_id'] + '/' + SUFFIX[role]):
                raise ValueError('metadata outside exact match/role')
            if role in ('root_manifest', 'canonical_manifest') and n not in (13, 15):
                raise ValueError('unlisted new parent')
            if (role == 'demo' or role in ('participants', 'match_metadata') and n not in (13, 15)):
                if public['parent'] not in components[component]['members']:
                    raise ValueError('parent outside component family')
        expected = public['expected_sha256']
        if expected is not None and (not isinstance(expected, str) or not SHA.fullmatch(expected)):
            raise ValueError('invalid expected SHA')
        if role in ('participants', 'match_metadata', 'canonical_manifest'):
            if public['descriptor_path'] != SUFFIX[role]: raise ValueError('descriptor role mismatch')
            if component in ('C013', 'C015'):
                if public['parent'] != 'R' + component[1:] or expected is not None:
                    raise ValueError('closed deferred parent required')
            elif expected is None: raise ValueError('B2 descriptor pin required')
        if role in ('root_manifest', 'exposure_summary') and expected is not None:
            raise ValueError('first capture must be explicit')
        key = (public['root'], relative)
        if key in paths: raise ValueError('duplicate target')
        paths.add(key); targets.append({**locked, 'path': relative})
    return targets


def _hash_demo(path, reader, binary, maximum):
    row = {'read_status': 'unread', 'bytes': None, 'sha256': None}
    try:
        if reader.expired(): row['read_status'] = 'time_limit'; return row
        path = _checked(path); before = path.lstat(); row['bytes'] = before.st_size
        if not stat.S_ISREG(before.st_mode) or not before.st_size: raise ValueError('nonregular/empty demo')
        if before.st_size > maximum - binary['bytes']:
            row['read_status'] = 'byte_budget'; return row
        stream, opened = _open_regular(path)
        digest, remaining = hashlib.sha256(), opened.st_size
        with stream:
            if _identity(before) != _identity(opened): raise ValueError('changed before hash')
            while remaining:
                if reader.expired(): row['read_status'] = 'time_limit'; return row
                chunk = stream.read(min(1024**2, remaining))
                if not chunk: raise ValueError('short read')
                remaining -= len(chunk); binary['bytes'] += len(chunk); digest.update(chunk)
            if (_identity(opened) != _identity(os.fstat(stream.fileno()))
                    or _identity(opened) != _identity(_checked(path).lstat())):
                raise ValueError('changed during hash')
        row.update(read_status='complete', sha256=digest.hexdigest())
    except (OSError, ValueError) as error:
        row.update(read_status='source_rejected', sha256=None, failure=_source_failure(error))
    return row


def _identity_issue(payload, match, demo=False):
    identity = _fact(payload, ['match_id'])
    if identity['status'] != 'known': return 'match_identity_not_accredited'
    if identity['value'] != match['match_id']: return 'match_identity_conflict'
    if demo:
        checksum = _fact(payload, ['checksum', 'demo_checksum_sha256', 'lineage.demo_checksum_sha256'], SHA)
        if checksum['status'] == 'unknown': return 'demo_hash_not_accredited'
        if checksum['status'] == 'contradictory' or checksum['value'] != match['demo_sha256']: return 'demo_hash_conflict'
    return None


def run_collection(scope_path, scope_sha256, source_root, output, *, workspace=WORKSPACE,
                   limits=Limits(max_bytes=48 * 1024**2), max_demo_bytes=20 * 1024**3):
    if type(max_demo_bytes) is not int or not 0 <= max_demo_bytes <= 20 * 1024**3:
        raise ValueError('binary budget exceeds scope')
    if not isinstance(scope_sha256, str) or not SHA.fullmatch(scope_sha256):
        raise ValueError('explicit scope pin required')
    if limits.max_bytes > 48 * 1024**2: raise ValueError('reserve16 MiB for administrative JSON')
    workspace, source, output = map(_local_absolute, (workspace, source_root, output))
    scope_path = _local_absolute(scope_path)
    if (not output.is_relative_to(workspace / 'outputs') or output == workspace / 'outputs'
            or not scope_path.is_relative_to(workspace / 'outputs')):
        raise ValueError('workspace dedicated paths required')
    _output_directory(output, workspace, source)
    reader, binary = MetadataReader(limits), {'bytes': 0}
    inputs, records, private_records, targets, projections = {}, [], [], None, {}
    receipt, scope = reader.read(scope_path, scope_sha256); inputs['scope'] = receipt
    local, preflight = None, 'inputs_rejected'
    if scope is not None:
        try:
            private_path = _relative(scope['local_file']['path'])
            if len(private_path.parts) != 1: raise ValueError('local custody sibling required')
            if not isinstance(scope['local_file']['sha256'], str) or not SHA.fullmatch(scope['local_file']['sha256']):
                raise ValueError('local custody pin required')
            receipt, local = reader.read(scope_path.parent / private_path, scope['local_file']['sha256'])
            inputs['local'] = receipt
            if local is not None:
                preflight = 'scope_rejected'; targets = _authorize(scope, local, source); preflight = 'passed'
        except (ValueError, KeyError, TypeError, AttributeError): targets = None
    history, anchors = [], list(scope.get('inherited_demo_anchors', [])) if targets is not None else []
    roots = {}
    if targets is not None:
        direct_ids = {m['match_id'] for m in local['expected_matches'].values()}
        priorities = {'root_manifest': 0, 'canonical_manifest': 1, 'participants': 2,
                      'match_metadata': 3, 'exposure_summary': 4, 'demo': 5}
        for target in sorted(targets, key=lambda r: (priorities[r['role']], r['alias'])):
            row = {k: target[k] for k in ('alias', 'role', 'component', 'parent', 'expected_sha256')}
            row.update(read_status='unread', bytes=None, sha256=None, link_status='not_accredited', issues=[])
            records.append(row)
            path = (workspace if target['root'] == 'workspace' else source) / target['path']
            restricted = {'alias': row['alias'], 'path': target['path']}; private_records.append(restricted)
            expected = target['expected_sha256']
            if target.get('parent') in ('R013', 'R015'):
                parent = roots.get(target['parent'])
                descriptors = [a for a in parent.get('artifacts', []) if isinstance(a, dict)
                               and a.get('path') == target['descriptor_path']] if parent else []
                if len(descriptors) != 1 or not isinstance(descriptors[0].get('sha256'), str) or not SHA.fullmatch(descriptors[0]['sha256']):
                    row['read_status'] = 'dependency_not_accredited'; continue
                expected = descriptors[0]['sha256']; row['effective_sha256'] = expected
            if row['role'] == 'demo':
                row.update(_hash_demo(path, reader, binary, max_demo_bytes))
                if row['read_status'] == 'complete':
                    row['link_status'] = 'accredited' if row['sha256'] == expected else 'rejected'
                    if row['link_status'] == 'rejected': row['read_status'] = 'integrity_mismatch'
                    else: anchors.append({'component': row['component'], 'demo_alias': row['alias'], 'sha256': row['sha256']})
                continue
            receipt, payload = reader.read(path, expected); row.update(receipt)
            if payload is None: continue
            try:
                role = row['role']
                match = local['expected_matches'].get(row['component'])
                issue = _identity_issue(payload, match, role in ('root_manifest', 'canonical_manifest')) if role != 'exposure_summary' else None
                if issue:
                    row['issues'].append(issue); raise ValueError('metadata identity rejected')
                if role == 'root_manifest':
                    if not isinstance(payload.get('artifacts'), list):
                        row['issues'].append('invalid_descriptor_container'); raise ValueError('artifact list required')
                    roots[row['alias']] = payload
                elif role == 'canonical_manifest':
                    if payload.get('schema_id') != 'stratai.canonical_manifest@3': raise ValueError('unsupported schema')
                    projected = canonical_metadata.project(payload)
                    public_projection = canonical_metadata.public_projection(projected, direct_ids)
                    row['map'] = public_projection['facts']['map']
                    row['versions'] = {key: value for key, value in public_projection['versions'].items()
                                       if not re.search(r'7656119\d{10}', key + value)}
                    row['producer_build'] = public_projection['facts']['producer_build']
                    if re.search(r'7656119\d{10}', json.dumps(row['producer_build'])):
                        row['producer_build'] = {'status': 'unknown', 'value': None, 'reason': 'withheld_identity_like_value'}
                elif role == 'participants':
                    projections[row['alias']] = identity_metadata.participants(payload)
                elif role == 'match_metadata':
                    checksum = payload.get('source', {}).get('checksum_sha256') if isinstance(payload.get('source'), dict) else None
                    if checksum is not None and checksum != match['demo_sha256']:
                        row['issues'].append('demo_hash_conflict'); raise ValueError('declared checksum conflict')
                    row.update(identity_metadata.match_metadata(payload, direct_ids))
                elif role == 'exposure_summary':
                    digest = identity_metadata.exposure_source(payload, local['W01_reference'])
                    if digest: history.append({'source': row['alias'], 'demo_sha256': digest})
                row['link_status'] = 'not_applicable' if role == 'exposure_summary' else 'accredited'
                row['projection_status'] = 'projected'
            except (ValueError, KeyError, TypeError, AttributeError):
                row.update(link_status='rejected', projection_status='rejected')
        steam_ids = sorted({p['steam_id'] for players in projections.values() for p in players})
        aliases = {steam: f'P{n:04d}' for n, steam in enumerate(steam_ids, 1)}
        for row in records:
            if row['alias'] in projections:
                players = projections[row['alias']]
                row['participants'] = [{'participant': aliases[p['steam_id']], 'team_id': p['team_id']} for p in players]
                next(r for r in private_records if r['alias'] == row['alias'])['players'] = players
    else: aliases = {}
    linked_hashes = {h['demo_sha256'] for h in history}
    linked_components = sorted({a['component'] for a in anchors if a['sha256'] in linked_hashes})
    exposure = {'W01_status': 'contradictory' if len(linked_hashes) > 1 else 'linked_development' if linked_components else 'unresolved',
                'components': linked_components, 'evidence': history, 'unknown_is_not_unexposed': True}
    exact = defaultdict(list)
    for row in records:
        if row['sha256']: exact[('demo' if row['role'] == 'demo' else 'metadata', row['sha256'])].append(row['alias'])
    for anchor in anchors[:15] if targets is not None else []:
        exact[('demo', anchor['sha256'])].append(anchor['demo_alias'])
    complete = targets is not None and all(r['read_status'] in ('read', 'complete') and r['link_status'] in ('accredited', 'not_applicable') for r in records)
    result = {'report_format': 'stratai.b3_source_collection@1', 'status': 'complete_for_closed_sources' if complete else 'partial',
        'preflight_status': preflight, 'input_receipts': inputs, 'JSON_bytes_read': reader.bytes_read,
        'demo_bytes_read': binary['bytes'], 'seconds': round(time.monotonic() - reader.started, 6),
        'limits': {'max_json_file_bytes': limits.max_file_bytes, 'max_json_bytes': limits.max_bytes,
                   'max_demo_bytes': max_demo_bytes, 'max_seconds': limits.max_seconds},
        'records': records, 'inherited_and_new_anchors': anchors,
        'base_components': scope['base_components'] if targets is not None else [], 'exposure': exposure,
        'exact_duplicates': [{'kind': kind, 'sha256': digest, 'aliases': members}
                             for (kind, digest), members in exact.items() if len(members) > 1],
        'counts': {'selected': len(records), 'demo_complete': sum(r['role'] == 'demo' and r['read_status'] == 'complete' for r in records),
                   'JSON_read': sum(r['role'] != 'demo' and r['read_status'] == 'read' for r in records),
                   'participants_projected': sum('participants' in r for r in records),
                   'read_statuses': dict(Counter(r['read_status'] for r in records))},
        'split_assigned': False, 'custody_appointments': [],
        'limitations': ['Metadata declarations do not certify binary parseability/replay or independent exposure',
                       'B1 anchors inherited, not rehashed; organization/series/game patch not established',
                       'Participant and team aliases are audit custody only, never model features',
                       'One cooperative clock cannot preempt a blocked filesystem call']}
    _output_directory(output, workspace, source); output.mkdir(exist_ok=True); _checked(output)
    _write_new(output, 'custody.local.json', {'usage': 'restricted audit custody; never model input',
        'records': private_records, 'participant_aliases': aliases})
    _write_new(output, 'collection.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scope', type=Path, required=True); parser.add_argument('--scope-sha256', required=True)
    parser.add_argument('--source-root', type=Path, required=True); parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = run_collection(args.scope, args.scope_sha256, args.source_root, args.output)
    print(json.dumps({k: result[k] for k in ('status', 'counts', 'JSON_bytes_read', 'demo_bytes_read', 'seconds')}))


if __name__ == '__main__': main()
