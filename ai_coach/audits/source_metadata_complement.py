"""Bounded B2-C canonical metadata and exposure complement. No artifact following."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
import time

from ai_coach.audits import canonical_metadata as canonical
from ai_coach.audits.local_source_inventory import WORKSPACE, _checked, _output_directory
from ai_coach.audits.source_metadata_dossier import (
    SHA, Limits, MetadataReader, _local_absolute, _relative, _write_new,
)

EXPOSURE_PATHS = {
    'X001': 'outputs/stratai-replay-refinement-20261006/selection.json',
    'X002': 'outputs/stratai-interpretation-audit-20261017/comparison-sampled/batch-declaration.json',
}
KNOWN_CASES = {'N01', 'N04', 'N10', 'W01'}
DEFAULT_INPUTS = {
    'b2': ('outputs/stratai-e2-b2-metadata-20261019/metadata/dossier.json',
           '06464c83d9281a3e53dc6446a58b98f9a1dffa050e132c4e6f0e1bc32bb68b96'),
    'custody': ('outputs/stratai-e2-b2-metadata-20261019/metadata/custody.local.json',
                'bf8117ecf8562453456e5a6f676f73497dbf3c093ab589453380e773613f6e9f'),
    'scope': ('outputs/stratai-e2-b2c-scope-20261019/scope-sources.json',
              'd1e4a41be15b46b9e9210bbc06c41d3bff305b7d6293171d52c467c72e96a057'),
    'scope_custody': ('outputs/stratai-e2-b2c-scope-20261019/sources.local.json',
                      '9d5060afea8f32a03a9ffe845436c03078e104594e17e6e07f1bf44a14e46495'),
}


def _rows(value):
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError('invalid record list')
    return value


def _targets(values, source):
    """Re-derive permissions from the pinned parent evidence, never from a path alone."""
    b2, custody, scope, local = (values[k] for k in DEFAULT_INPUTS)
    if b2.get('report_format') != 'stratai.source_metadata_dossier@1':
        raise ValueError('unsupported B2 report')
    parent_rows = _rows(b2.get('records'))
    private_rows = _rows(custody.get('records'))
    private = {r['alias']: r for r in private_rows}
    components = _rows(b2.get('components'))
    component_by_member = {member: row for row in components for member in row['members']}
    planned, restricted = _rows(scope.get('canonical_sources')), _rows(local.get('canonical_sources'))
    parents = [r for r in parent_rows if r.get('kind') == 'bundle_manifest']
    if not len(planned) == len(restricted) == len(parents) or len(parents) > 29:
        raise ValueError('canonical population differs from B2')
    targets = []
    for index, (parent, proposed, locked) in enumerate(zip(parents, planned, restricted), 1):
        metadata = private[parent['alias']]
        root_path = _relative(metadata['path'])
        if root_path.name != 'manifest.json':
            raise ValueError('parent is not a manifest')
        descriptors = [r for r in _rows(metadata.get('artifacts')) if r.get('path') == 'canonical/manifest.json']
        if len(descriptors) != 1 or not SHA.fullmatch(descriptors[0].get('sha256', '')):
            raise ValueError('canonical descriptor missing or ambiguous')
        descriptor = descriptors[0]
        component = component_by_member[parent['alias']]
        expected = {'alias': f'M{index:03d}', 'role': 'canonical_metadata',
                    'parent_alias': parent['alias'], 'component': component['alias'],
                    'descriptor_index': descriptor['index'], 'expected_sha256': descriptor['sha256']}
        if any(proposed.get(k) != v or locked.get(k) != v for k, v in expected.items()):
            raise ValueError('scope does not match parent descriptor')
        relative = (root_path.parent / 'canonical/manifest.json').as_posix()
        if (_relative(locked.get('relative_path')).as_posix() != relative
                or _local_absolute(locked.get('root', '')) != source):
            raise ValueError('scope path escapes derived source')
        targets.append({**expected, 'path': source / relative, 'private_path': relative,
                        'parent': parent, 'parent_facts': metadata['facts']})
    if len({t['path'] for t in targets}) != len(targets):
        raise ValueError('duplicate source target')
    catalogs = _rows(scope.get('exposure_catalogs'))
    if len(catalogs) != 2 or {r.get('alias') for r in catalogs} != set(EXPOSURE_PATHS):
        raise ValueError('exposure population differs from authorization')
    for catalog in catalogs:
        if (catalog.get('workspace_path') != EXPOSURE_PATHS[catalog['alias']]
                or catalog.get('expected_sha256') is not None):
            raise ValueError('unapproved exposure catalog')
        _relative(catalog['workspace_path'])
    return targets, components, private, catalogs


def _parent_conflicts(projected, target):
    issues = []
    for field in ('match_identity', 'demo_hash'):
        actual = projected['facts'][field]
        previous = target['parent_facts'].get(field, {})
        if actual['status'] == 'contradictory':
            issues.append(field + '_internal_conflict')
        elif actual['status'] == 'known' and previous.get('status') == 'known' and actual['value'] != previous.get('value'):
            issues.append(field + '_parent_conflict')
        elif actual['status'] != 'known' or previous.get('status') != 'known':
            issues.append(field + '_not_accredited')
    for field, key in [('parser_version', 'parser_schema_version'), ('export_version', 'export_format_version')]:
        actual = projected['facts'][field]
        expected = target['parent'].get('versions', {}).get(key)
        if actual['status'] == 'contradictory' or (expected and actual['status'] == 'known' and actual['value'] != expected):
            issues.append(field + '_conflict')
    return issues


def _project_catalog(alias, payload):
    if alias == 'X001':
        checksum = payload.get('source_sha256')
        cases = payload.get('cases')
        selected = sorted({r.get('case_id') for r in cases if isinstance(r, dict)
                           and isinstance(r.get('case_id'), str)
                           and r['case_id'] in KNOWN_CASES}) if isinstance(cases, list) else []
        return {'source_demo_sha256': checksum if isinstance(checksum, str) and SHA.fullmatch(checksum) else None,
                'known_cases': selected, 'development_declared': payload.get('independent_evaluation') is False,
                'source_alias_reference': canonical.reference('source_alias', payload.get('source_alias'))}
    references = []
    inputs = payload.get('inputs')
    if isinstance(inputs, dict):
        for case in sorted(KNOWN_CASES):
            entry = inputs.get(case)
            if not isinstance(entry, dict):
                continue
            checksum = entry.get('sha256')
            if not isinstance(checksum, str) or not SHA.fullmatch(checksum):
                continue
            references.append({'case': case, 'input_sha256': checksum,
                               'reference': canonical.reference(f'inputs.{case}.path', entry.get('path')),
                               'identity_resolution': 'unresolved_input_reference'})
    checksum = payload.get('source_declaration_sha256')
    return {'input_references': references,
            'prior_declaration_sha256': checksum if isinstance(checksum, str) and SHA.fullmatch(checksum) else None}


def _components(base, private, records, local_records, exposures, demos):
    result = []
    demo_hashes = {r['alias']: r['sha256'] for r in demos}
    known_exposure = exposures.get('X001', {})
    for component in base:
        alias = component['alias']
        observed = [row for row in records if row.get('component') == alias]
        accepted = [local_records[row['alias']] for row in observed if row.get('link_status') == 'accredited']
        identity = component['identity_status']
        conflicts = [reason for row in observed for reason in row.get('issues', []) if not reason.endswith('not_accredited')]
        if conflicts:
            identity = 'contradictory'
        maps = {p['facts']['map']['value'] for p in accepted if p['facts']['map']['status'] == 'known'}
        map_fact = {'status': 'known' if len(maps) == 1 else 'contradictory' if maps else 'unknown',
                    'value': next(iter(maps)) if len(maps) == 1 else None,
                    'evidence': [{'source': row['alias'], **e} for row in observed
                                 if row.get('link_status') == 'accredited'
                                 for e in local_records[row['alias']]['facts']['map']['evidence']]}
        if len(maps) > 1:
            conflicts.append('map_conflict'); identity = 'contradictory'
        anchored_hashes = {demo_hashes[m] for m in component['members'] if m in demo_hashes}
        declared_hashes = {private[m].get('facts', {}).get('demo_hash', {}).get('value')
                           for m in component['members'] if m in private}
        exposure_status, evidence = 'unknown', []
        if known_exposure.get('development_declared') and known_exposure.get('known_cases'):
            checksum = known_exposure.get('source_demo_sha256')
            if checksum and checksum in anchored_hashes and identity == 'accredited':
                exposure_status = 'known_development'
            elif checksum and checksum in declared_hashes:
                exposure_status = 'proposed_match'
            if exposure_status != 'unknown':
                evidence = [{'source': 'X001', 'field': 'source_sha256',
                             'known_cases': known_exposure['known_cases'], 'basis': 'demo_hash'}]
        result.append({'alias': alias, 'members': component['members'], 'identity_status': identity,
            'documentary_identity': 'corroborated' if accepted and not conflicts else 'not_accredited',
            'demo_integrity': 'inherited_B1' if anchored_hashes else 'not_accredited',
            'map': map_fact, 'game_build': canonical._unknown('no_admitted_game_build_field'),
            'patch': canonical._unknown('no_admitted_game_patch_field'),
            'exposure': {'status': exposure_status, 'evidence': evidence},
            'usage': 'quarantined' if identity == 'contradictory' else 'development_only'
                     if exposure_status == 'known_development' else 'unassigned',
            'conflicts': conflicts, 'participant_overlap': 'not_checked', 'test_eligible': False})
    return result


def run_complement(source_root, output, *, workspace=WORKSPACE, inputs=DEFAULT_INPUTS, limits=Limits()):
    reader = MetadataReader(limits)
    workspace, output = _local_absolute(workspace), _local_absolute(output)
    if output == workspace / 'outputs' or not output.is_relative_to(workspace / 'outputs'):
        raise ValueError('output outside workspace outputs')
    source = _checked(_local_absolute(source_root))
    output = _output_directory(output, workspace, source)
    if set(inputs) != set(DEFAULT_INPUTS):
        raise ValueError('four pinned inputs required')
    values, input_receipts, preflight_failure = {}, {}, None
    for name in DEFAULT_INPUTS:
        relative, expected = inputs[name]
        _relative(relative)
        if not isinstance(expected, str) or not SHA.fullmatch(expected):
            raise ValueError('input pin required')
        receipt, value = reader.read(workspace / relative, expected)
        input_receipts[name] = receipt
        if value is None:
            preflight_failure = 'inputs_rejected'
            break
        values[name] = value
    records, restricted, local_records, exposures, components = [], [], {}, {}, []
    direct_ids = set()
    target_data = None
    if len(values) == 4:
        try:
            target_data = _targets(values, source)
        except (ValueError, KeyError, TypeError, AttributeError):
            preflight_failure = 'scope_rejected'
    if target_data is not None:
        targets, base, private, catalogs = target_data
        direct_ids = {e['value'] for row in private.values()
                      for e in row.get('facts', {}).get('match_identity', {}).get('evidence', [])}
        for target in targets:
            row = {k: target[k] for k in ('alias', 'role', 'component', 'parent_alias')}
            row.update(facts={}, versions={}, link_status='not_accredited', issues=[])
            records.append(row)
            receipt, payload = reader.read(target['path'], target['expected_sha256'])
            row.update(receipt)
            local = {'alias': target['alias'], 'path': target['private_path'], 'projection': None}
            restricted.append(local)
            if payload is None:
                continue
            if payload.get('schema_id') != 'stratai.canonical_manifest@3':
                row['projection_status'] = 'unsupported_schema'
                continue
            projected = canonical.project(payload)
            local['projection'] = projected
            local_records[row['alias']] = projected
            direct_ids.update(e['value'] for e in projected['facts']['match_identity']['evidence'])
            row['issues'] = _parent_conflicts(projected, target)
            row['link_status'] = ('rejected' if any(not issue.endswith('not_accredited') for issue in row['issues'])
                                  else 'not_accredited' if row['issues'] else 'accredited')
            row['projection_status'] = 'projected'
        for catalog in catalogs:
            alias = catalog['alias']
            receipt, payload = reader.read(workspace / catalog['workspace_path'])
            row = {'alias': alias, 'role': 'exposure_metadata', 'facts': {}, 'versions': {},
                   'link_status': 'not_applicable', 'integrity': 'first_read_capture', **receipt}
            records.append(row)
            if payload is not None:
                exposures[alias] = _project_catalog(alias, payload)
                restricted.append({'alias': alias, 'path': catalog['workspace_path'], 'projection': exposures[alias]})
        components = _components(base, private, records, local_records, exposures, values['b2'].get('demos', []))
        # Project only after all direct IDs have been collected across sources.
        for row in records:
            if row['alias'] in local_records:
                row.update(canonical.public_projection(local_records[row['alias']], direct_ids))
        for component in components:
            projected = {'facts': {'map': component['map']}, 'versions': {}, 'other_hashes': {},
                         'references': [], 'quality': {'flags': []}}
            component['map'] = canonical.public_projection(projected, direct_ids)['facts']['map']
    partial = (target_data is None or reader.stop_reasons or any(r['read_status'] != 'read'
               or r.get('projection_status') == 'unsupported_schema' or r.get('link_status') == 'rejected' for r in records))
    result = {'report_format': 'stratai.source_metadata_complement@1',
        'input_receipts': input_receipts, 'limits': asdict(limits),
        'bytes_read': reader.bytes_read, 'seconds': round(time.monotonic() - reader.started, 6),
        'stop_reasons': reader.stop_reasons,
        'preflight_status': preflight_failure or 'passed',
        'status': 'partial' if partial else 'complete_for_closed_metadata_scope',
        'records': records, 'components': components,
        'counts': {'source_json_selected': len(records),
                   'source_json_read': sum(r['read_status'] == 'read' for r in records),
                   'read_statuses': dict(Counter(r['read_status'] for r in records)),
                   'canonical_links': dict(Counter(r['link_status'] for r in records if r['role'] == 'canonical_metadata')),
                   'component_identity': dict(Counter(c['identity_status'] for c in components)),
                   'exposure': dict(Counter(c['exposure']['status'] for c in components))},
        'unresolved_known_inputs': [{'case': r['case'], 'input_sha256': r['input_sha256'],
                                     'source': 'X002', 'followed': False}
                                    for r in exposures.get('X002', {}).get('input_references', [])],
        'gate_b3': 'not_accredited', 'split_assigned': False,
        'limitations': ['No binary demo revalidation; B1 anchors inherited only',
                       'Producer build is not game patch; artifacts/replay not validated',
                       'Unknown exposure never enables independent test',
                       'Participant/team/series overlaps and personal custody not established',
                       'Closed population only; blocked filesystem calls are not preempted']}
    _output_directory(output, workspace, source)
    output.mkdir(exist_ok=True)
    _checked(output)
    _write_new(output, 'custody.local.json', {'usage': 'local audit custody only; never model input',
                                            'records': restricted})
    _write_new(output, 'complement.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = run_complement(args.source_root, args.output)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, f'complement rejected: {type(error).__name__}; check pins, scope and dedicated output\n')
    print(json.dumps({k: result[k] for k in ('status', 'counts', 'bytes_read', 'seconds', 'gate_b3')}))


if __name__ == '__main__':
    main()
