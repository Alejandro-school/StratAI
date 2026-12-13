"""B2 local evidence: bounded JSON metadata, with no artifact/demo traversal.

The public dossier contains opaque aliases. Direct match IDs and paths are
retained only in custody.local.json; neither file is a model input or a split.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import stat
import time
from urllib.parse import urlsplit, urlunsplit

from ai_coach.audits.local_source_inventory import (
    WORKSPACE, _checked, _identity, _open_regular, _output_directory,
)

SHA = re.compile(r'[0-9a-f]{64}')
TOKEN = re.compile(r'[A-Za-z0-9_.+@:/-]{1,160}')
MATCH = re.compile(r'[A-Za-z0-9_.-]{1,100}')


@dataclass(frozen=True)
class Limits:
    max_file_bytes: int = 2 * 1024**2
    max_bytes: int = 64 * 1024**2
    max_seconds: float = 1800

    def __post_init__(self):
        for value, ceiling in ((self.max_file_bytes, 2 * 1024**2),
                               (self.max_bytes, 64 * 1024**2)):
            if type(value) is not int or not 0 <= value <= ceiling:
                raise ValueError('byte limit exceeds authorized scope')
        if (type(self.max_seconds) not in (int, float) or not math.isfinite(self.max_seconds)
                or not 0 <= self.max_seconds <= 1800):
            raise ValueError('time limit exceeds authorized scope')


def _relative(value):
    """Lexical rejection MUST precede resolve/lstat/open (including UNC)."""
    if (not isinstance(value, str) or not value or '\\' in value or ':' in value
            or any(ord(c) < 32 for c in value)):
        raise ValueError('unsafe relative path')
    posix, windows = PurePosixPath(value), PureWindowsPath(value)
    if (posix.is_absolute() or windows.drive or windows.root
            or any(p in ('', '.', '..') or p.startswith('.') for p in value.split('/'))):
        raise ValueError('unsafe relative path')
    return posix


def _local_absolute(path):
    path = Path(path).absolute()
    if '..' in path.parts or str(path).startswith(('\\\\', '//')):
        raise ValueError('nonlocal or traversing root rejected')
    return path


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key')
        result[key] = value
    return result


def _invalid_constant(value):
    raise ValueError('nonfinite JSON number')


def _source_failure(error):
    """Actionable filesystem categories without exception messages or paths."""
    reason = ('not_found' if isinstance(error, FileNotFoundError) else
              'permission_denied' if isinstance(error, PermissionError) else
              'filesystem_error' if isinstance(error, OSError) else 'safety_or_stability_rejected')
    return {'reason': reason, **{key: getattr(error, key) for key in ('errno', 'winerror')
                                if type(getattr(error, key, None)) is int}}


class MetadataReader:
    def __init__(self, limits):
        self.limits = limits
        self.started = time.monotonic()
        self.bytes_read = 0
        self.stop_reasons = []

    def expired(self):
        return time.monotonic() - self.started >= self.limits.max_seconds

    def read(self, path, expected_hash=None, expected_bytes=None):
        row = {'read_status': 'unread', 'bytes': None, 'sha256': None}
        try:
            if self.expired():
                row['read_status'] = 'time_limit'
                return row, None
            path = _checked(path)
            before = path.lstat()
            row['bytes'] = before.st_size
            if not stat.S_ISREG(before.st_mode):
                raise ValueError('not regular')
            if before.st_size > self.limits.max_file_bytes:
                row['read_status'] = 'file_limit'
                return row, None
            if before.st_size > self.limits.max_bytes - self.bytes_read:
                row['read_status'] = 'byte_budget'
                return row, None
            stream, opened = _open_regular(path)
            with stream:
                if _identity(before) != _identity(opened):
                    raise ValueError('changed before read')
                chunks, remaining = [], opened.st_size
                while remaining:
                    if self.expired():
                        row['read_status'] = 'time_limit'
                        return row, None
                    chunk = stream.read(min(65536, remaining))
                    if not chunk:
                        raise ValueError('short read')
                    self.bytes_read += len(chunk)
                    remaining -= len(chunk)
                    chunks.append(chunk)
                if (_identity(opened) != _identity(os.fstat(stream.fileno()))
                        or _identity(opened) != _identity(_checked(path).lstat())):
                    raise ValueError('changed during read')
            raw = b''.join(chunks)
            row['sha256'] = hashlib.sha256(raw).hexdigest()
            if ((expected_hash is not None and row['sha256'] != expected_hash)
                    or (expected_bytes is not None and len(raw) != expected_bytes)):
                row['read_status'] = 'integrity_mismatch'
                return row, None
            if self.expired():
                row['read_status'] = 'time_limit'
                return row, None
            try:
                payload = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=_pairs,
                                     parse_constant=_invalid_constant)
                if not isinstance(payload, dict):
                    raise ValueError('object required')
            except (ValueError, UnicodeError, RecursionError):
                row['read_status'] = 'invalid_json'
                return row, None
            row['read_status'] = 'read'
            return row, payload
        except (OSError, ValueError) as error:
            row.update(read_status='source_rejected', sha256=None, failure=_source_failure(error))
            return row, None
        finally:
            status = row['read_status']
            if status in ('time_limit', 'byte_budget') and status not in self.stop_reasons:
                self.stop_reasons.append(status)


def _at(payload, path):
    for part in path.split('.'):
        if not isinstance(payload, dict):
            return None
        payload = payload.get(part)
    return payload


def _fact(payload, paths, pattern=TOKEN):
    evidence = []
    for path in paths:
        value = _at(payload, path)
        if isinstance(value, str) and pattern.fullmatch(value):
            evidence.append({'field': path, 'value': value})
    values = {x['value'] for x in evidence}
    return {'status': 'contradictory' if len(values) > 1 else 'known' if values else 'unknown',
            'value': next(iter(values)) if len(values) == 1 else None, 'evidence': evidence}


def project_metadata(payload):
    """Allowlist only; do not recursively copy source data or quality narratives."""
    facts = {
        'match_identity': _fact(payload, ['match_id', 'source_match_id'], MATCH),
        'demo_hash': _fact(payload, ['checksum', 'demo_sha256', 'demo_checksum_sha256',
                                   'lineage.demo_checksum_sha256'], SHA),
        'map': _fact(payload, ['map_name', 'lineage.map_name'], re.compile(r'de_[a-z0-9_]{1,60}')),
        'game_build': _fact(payload, ['game_build', 'lineage.game_build']),
        'patch': _fact(payload, ['patch', 'lineage.patch']),
        # build_identifier is a PRODUCER build, never proof of a CS2 patch.
        'producer_build': _fact(payload, ['build_identifier', 'lineage.build_identifier.value']),
        'origin': _fact(payload, ['source_provider', 'source', 'lineage.metadata_source.provider'],
                        re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,40}')),
        'metadata_availability': _fact(payload, ['lineage.metadata_source.status'], MATCH),
    }
    versions = {}
    for path in ('schema_id', 'parser_schema_version', 'parser_version', 'export_format_version',
                 'validator_version', 'validation_status', 'lineage.parser_version',
                 'lineage.demoinfocs_version', 'lineage.export_format_version',
                 'lineage.validator_version',
                 'lineage.build_identifier.status', 'lineage.build_identifier.source'):
        value = _at(payload, path)
        if isinstance(value, str) and TOKEN.fullmatch(value):
            versions[path] = value
    for path in ('transformation_versions', 'lineage.algorithm_versions', 'lineage.schema_versions'):
        mapping = _at(payload, path)
        if isinstance(mapping, dict):
            for key, value in mapping.items():
                if (isinstance(key, str) and TOKEN.fullmatch(key)
                        and isinstance(value, str) and TOKEN.fullmatch(value)):
                    versions[f'{path}.{key}'] = value
    # Keep declared artifact identities separate from demo identity. Never stat/open them.
    artifacts = []
    for index, item in enumerate(payload.get('artifacts', []) if isinstance(payload.get('artifacts'), list) else []):
        if not isinstance(item, dict):
            continue
        artifact = {'index': index, 'verification': 'not_read', 'path_status': 'rejected'}
        try:
            artifact['path'] = _relative(item.get('path')).as_posix()
            artifact['path_status'] = 'lexically_relative_not_followed'
        except ValueError:
            pass
        for field in ('sha256', 'schema_id', 'artifact_type'):
            value = item.get(field)
            if isinstance(value, str) and (SHA if field == 'sha256' else TOKEN).fullmatch(value):
                artifact[field] = value
        artifacts.append(artifact)
    return facts, versions, artifacts


def _reconcile(records, demos, name_proposals):
    """Only positive hash/explicit match evidence joins components; names never do."""
    nodes = {r['alias']: r for r in records}
    nodes.update({d['alias']: d for d in demos})
    parent = {alias: alias for alias in nodes}
    def root(alias):
        while parent[alias] != alias:
            alias = parent[alias]
        return alias
    def join(aliases):
        for alias in aliases[1:]:
            parent[root(alias)] = root(aliases[0])
    hashes, matches, exact = defaultdict(list), defaultdict(list), defaultdict(list)
    for row in records:
        if row.get('sha256'):
            exact[('metadata', row['sha256'])].append(row['alias'])
        if row['read_status'] != 'read':
            continue
        for key, group in [('demo_hash', hashes), ('match_identity', matches)]:
            fact = row['facts'][key]
            # Conflicting claims are still grouped conservatively for quarantine.
            for value in {x['value'] for x in fact['evidence']}:
                group[value].append(row['alias'])
    for demo in demos:
        hashes[demo['sha256']].append(demo['alias'])
        exact[('demo', demo['sha256'])].append(demo['alias'])
    links = []
    for kind, groups in [('demo_hash', hashes), ('explicit_match', matches)]:
        for aliases in groups.values():
            aliases = sorted(set(aliases))
            if len(aliases) > 1:
                join(aliases)
                links.append({'aliases': aliases, 'basis': kind, 'status': 'accredited',
                              'scope': 'B1_bytes_to_metadata' if kind == 'demo_hash' else 'documented_identity'})
    components, contradictions = [], []
    groups = defaultdict(list)
    for alias in nodes:
        groups[root(alias)].append(alias)
    for aliases in sorted(groups.values(), key=lambda a: min(a)):
        rows = [nodes[a] for a in aliases if a in {r['alias'] for r in records}]
        conflicts = []
        for field in ('match_identity', 'demo_hash', 'map', 'game_build', 'patch'):
            evidence = [{'alias': r['alias'], **e} for r in rows
                        for e in r.get('facts', {}).get(field, {}).get('evidence', [])]
            conflict = len({e['value'] for e in evidence}) > 1
            if field == 'demo_hash':
                # Several encodings can document the same match. Only mutually
                # incompatible hash claims WITHIN a record contradict its bytes.
                conflict = any(r.get('facts', {}).get(field, {}).get('status') == 'contradictory'
                               for r in rows)
            if conflict:
                conflicts.append(field)
                contradictions.append({'aliases': sorted(aliases), 'field': field,
                                       'evidence': evidence})
        has_match = any(r.get('facts', {}).get('match_identity', {}).get('status') == 'known' for r in rows)
        has_anchor = any(nodes[a].get('kind') == 'demo' for a in aliases)
        status = ('contradictory' if conflicts else 'accredited' if has_match and has_anchor
                  and len(aliases) > 1 else 'proposed' if has_match else 'unknown')
        component = {'alias': f'C{len(components) + 1:03d}', 'members': sorted(aliases),
                     'identity_status': status, 'conflicting_fields': conflicts,
                     'demo_representation_status': ('same_match_different_demo_bytes_content_unverified'
                         if len({e['value'] for r in rows for e in r.get('facts', {}).get(
                             'demo_hash', {}).get('evidence', [])}) > 1
                         else 'single_or_unknown_demo_hash'),
                     'exposure': {'status': 'unknown', 'reason': 'no_linked_exposure_register_in_authorized_metadata'},
                     'test_eligible': False}
        components.append(component)
        if conflicts:
            for link in links:
                if set(link['aliases']).intersection(aliases):
                    link.update(status='rejected', reason='component_contradiction')
    for left, right in name_proposals:
        links.append({'aliases': [left, right], 'basis': 'filename_only', 'status': 'proposed'})
    duplicates = [{'kind': kind, 'sha256': digest, 'aliases': sorted(aliases),
                   'basis': 'B1_bytes' if kind == 'demo' else 'B2_bytes'}
                  for (kind, digest), aliases in exact.items() if len(aliases) > 1]
    return links, components, contradictions, duplicates


def _write_new(output, name, payload):
    with (output / name).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def _provenance_references(payload):
    references = []
    for field in ('source', 'lineage.metadata_source.source'):
        value = _at(payload, field)
        if not isinstance(value, str) or not 0 < len(value) <= 1024 or any(ord(c) < 32 for c in value):
            continue
        reference = {'field': field, 'value_sha256': hashlib.sha256(value.encode()).hexdigest(),
                     'followed': False}
        if '://' in value:
            try:
                parts = urlsplit(value)
                if parts.scheme in ('http', 'https') and parts.hostname:
                    reference['local_value'] = urlunsplit((parts.scheme, parts.hostname, parts.path, '', ''))
            except ValueError:
                pass
        else:
            reference['local_value'] = value
        references.append(reference)
    return references


def run_dossier(inventory, inventory_sha256, source_root, output, *, workspace=WORKSPACE, limits=Limits()):
    reader = MetadataReader(limits)
    workspace = _local_absolute(workspace)
    output = _local_absolute(output)
    if output == workspace / 'outputs' or not output.is_relative_to(workspace / 'outputs'):
        raise ValueError('output outside dedicated workspace outputs')
    if not isinstance(inventory_sha256, str) or not SHA.fullmatch(inventory_sha256):
        raise ValueError('inventory SHA-256 pin required')
    source = _checked(_local_absolute(source_root))
    output = _output_directory(output, workspace, source)
    inv_path = _local_absolute(inventory)
    if not inv_path.is_relative_to(_local_absolute(workspace)) or inv_path.is_relative_to(output):
        raise ValueError('inventory must be outside output within workspace')
    receipt, inv = reader.read(inv_path, inventory_sha256)
    if inv is None and receipt['read_status'] not in ('time_limit', 'byte_budget', 'file_limit'):
        raise ValueError('inventory integrity/JSON rejected')
    records, demos, proposals, custody = [], [], [], []
    if inv is not None:
        if (inv.get('report_format') != 'stratai.local_source_inventory@1'
                or _local_absolute(inv.get('source_root', '')) != source
                or not isinstance(inv.get('entries'), list) or len(inv['entries']) > 60):
            raise ValueError('inventory scope rejected')
        entries = inv['entries']
        if (len({e.get('alias') for e in entries}) != len(entries)
                or any(not re.fullmatch(r'F\d{3}', e.get('alias', '')) for e in entries)):
            raise ValueError('inventory aliases rejected')
        demo_paths = {}
        for entry in entries:
            if entry.get('kind') == 'demo' and entry.get('hash_status') == 'complete':
                _relative(entry['relative_path'])  # no filesystem access to demo
                if not SHA.fullmatch(entry.get('sha256', '')):
                    raise ValueError('inventory demo hash rejected')
                demo = {k: entry[k] for k in ('alias', 'kind', 'sha256', 'bytes')}
                demo['verification'] = 'B1_only_not_reread'
                demos.append(demo)
                demo_paths[entry['relative_path']] = entry['alias']
                custody.append({'alias': entry['alias'], 'path': entry['relative_path']})
        candidates = [e for e in entries if e.get('kind') == 'bundle_manifest' or (
            e.get('population') == 'demos' and e.get('kind') == 'excluded'
            and e.get('reason') == 'not_a_demo_source'
            and str(e.get('relative_path', '')).endswith('.dem.download.json'))]
        if (len(demos) > 15 or sum(e['kind'] == 'bundle_manifest' for e in candidates) > 29
                or sum(e['kind'] == 'excluded' for e in candidates) > 15):
            raise ValueError('inventory population exceeds B2')
        for entry in candidates:
            alias, relative = entry['alias'], entry['relative_path']
            row = {'alias': alias, 'kind': entry['kind'], 'facts': {}, 'versions': {}, 'artifacts': []}
            records.append(row)
            try:
                path = _relative(relative)
                if entry['kind'] == 'bundle_manifest' and path.name != 'manifest.json':
                    raise ValueError('not manifest')
            except ValueError:
                row.update(read_status='unsafe_path', bytes=None, sha256=None)
                continue
            expected = entry.get('sha256') if entry['kind'] == 'bundle_manifest' else None
            if entry['kind'] == 'bundle_manifest' and (entry.get('hash_status') != 'complete'
                    or not isinstance(expected, str) or not SHA.fullmatch(expected)):
                row.update(read_status='unverified_B1_manifest', bytes=None, sha256=None)
                continue
            read, payload = reader.read(source / relative, expected,
                                        entry.get('bytes') if expected else None)
            row.update(read)
            if payload is not None:
                row['facts'], row['versions'], row['artifacts'] = project_metadata(payload)
            references = _provenance_references(payload) if payload else []
            row['provenance_references'] = [{k: v for k, v in ref.items() if k != 'local_value'}
                                            for ref in references]
            row['deficits'] = [field for field, fact in row['facts'].items() if fact['status'] != 'known']
            if not row['facts']:
                row['deficits'] = ['metadata_unusable']
            custody.append({'alias': alias, 'path': relative, 'facts': row['facts'],
                            'versions': row['versions'], 'artifacts': row['artifacts']})
            custody[-1]['provenance_references'] = references
            # File names offer proposals, never match identity or map/patch facts.
            named_demo = relative.removesuffix('.download.json') if entry['kind'] == 'excluded' else (
                'demos/' + path.parent.name + '.dem')
            if named_demo in demo_paths:
                proposals.append((alias, demo_paths[named_demo]))
    links, components, contradictions, duplicates = _reconcile(records, demos, proposals)
    # Redact direct identity values from the portable dossier, including conflict evidence.
    public_records = json.loads(json.dumps(records))
    direct_ids = {e['value'] for row in records
                  for e in row.get('facts', {}).get('match_identity', {}).get('evidence', [])}
    def contains_identity(value):
        return isinstance(value, str) and any(re.search(
            r'(?<![A-Za-z0-9_])' + re.escape(identity) + r'(?![A-Za-z0-9_])', value)
            for identity in direct_ids)
    def public_value(value):
        return 'local_custody' if contains_identity(value) else value
    for row in public_records:
        # Redact only metadata content. Never touch audit aliases, statuses or
        # structural keys even when a direct ID happens to equal one of them.
        for name, fact in row['facts'].items():
            if name == 'demo_hash':
                continue
            fact['value'] = public_value(fact['value'])
            for evidence in fact['evidence']:
                evidence['value'] = public_value(evidence['value'])
        if 'match_identity' in row['facts']:
            fact = row['facts']['match_identity']
            fact['value'] = None
            fact['evidence'] = [{'field': e['field'], 'value': 'local_custody'} for e in fact['evidence']]
        versions = row['versions']
        row['versions'] = {k: public_value(v) for k, v in versions.items() if not contains_identity(k)}
        row['withheld_version_fields'] = len(versions) - len(row['versions'])
        for artifact in row['artifacts']:
            artifact.pop('path', None)
            for field in ('schema_id', 'artifact_type'):
                if field in artifact:
                    artifact[field] = public_value(artifact[field])
    public_conflicts = json.loads(json.dumps(contradictions))
    for conflict in public_conflicts:
        if conflict['field'] != 'demo_hash':
            for evidence in conflict['evidence']:
                evidence['value'] = ('local_custody' if conflict['field'] == 'match_identity'
                                     else public_value(evidence['value']))
    statuses = Counter(r['read_status'] for r in records)
    result = {'report_format': 'stratai.source_metadata_dossier@1',
              'inventory_sha256': inventory_sha256, 'inventory_receipt': receipt,
              'limits': asdict(limits), 'bytes_read': reader.bytes_read,
              'seconds': round(time.monotonic() - reader.started, 6),
              'status': 'partial' if reader.stop_reasons or any(r['read_status'] != 'read' for r in records)
                        or inv is None else 'complete_for_B1_metadata_only',
              'stop_reasons': reader.stop_reasons,
              'counts': {'B1_entries': len(inv['entries']) if inv else 0,
                         'B1_demos_reused': len(demos), 'metadata_selected': len(records),
                         'metadata_read': statuses['read'], 'read_statuses': dict(statuses),
                         'identity_components': dict(Counter(c['identity_status'] for c in components))},
              'demos': demos, 'records': public_records, 'links': links,
              'components': components, 'contradictions': public_conflicts,
              'exact_duplicates': duplicates, 'gate_b3': 'not_accredited',
              'limitations': ['B1 partial prefix, not a census or random sample',
                  'Demo hashes inherited from pinned B1, binaries not reread',
                  'Manifest declarations do not validate artifacts, replay, semantics or patch compatibility',
                  'Exposure unknown does not authorize test; no split assigned',
                  'Participant/team/series overlap and known-case exposure links need separately scoped sources',
                  'Cooperative deadline cannot interrupt a blocked filesystem operation']}
    _output_directory(output, workspace, source)
    output.mkdir(exist_ok=True)
    _checked(output)
    _write_new(output, 'custody.local.json', {'usage': 'local audit custody only; never model input',
               'inventory_sha256': inventory_sha256, 'records': custody, 'contradictions': contradictions})
    _write_new(output, 'dossier.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', type=Path, required=True)
    parser.add_argument('--inventory-sha256', required=True)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = run_dossier(args.inventory, args.inventory_sha256, args.source_root, args.output)
    except (OSError, ValueError) as error:
        parser.exit(2, f'dossier rejected: {type(error).__name__}; check pinned inventory and dedicated output\n')
    print(json.dumps({k: result[k] for k in ('status', 'counts', 'bytes_read', 'seconds', 'gate_b3')}))


if __name__ == '__main__':
    main()
