"""Allowlisted canonical-manifest audit projection, never gameplay/model input."""
import copy
from datetime import datetime
import hashlib
import re
from urllib.parse import urlsplit, urlunsplit

from ai_coach.audits.source_metadata_dossier import MATCH, SHA, _at, _fact

VERSION = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.+@-]{0,159}')


def _unknown(reason):
    return {'status': 'unknown', 'value': None, 'evidence': [], 'reason': reason}


def _producer_build(payload):
    node = _at(payload, 'lineage.build_identifier')
    if not isinstance(node, dict):
        return _unknown('not_documented')
    state, value = node.get('status'), node.get('value')
    result = _fact(payload, ['lineage.build_identifier.value'], VERSION)
    if state == 'observed' and result['status'] == 'known':
        return result
    if value is None and state in ('unavailable', 'operational_only', None):
        return _unknown('declared_unavailable_or_operational')
    result.update(status='contradictory', value=None, reason='incompatible_lineage_status')
    return result


def reference(field, value):
    """Preserve a bounded reference locally, removing URL credentials and tokens."""
    if not isinstance(value, str) or not 0 < len(value) <= 1024 or any(ord(c) < 32 for c in value):
        return None
    result = {'field': field, 'value_sha256': hashlib.sha256(value.encode()).hexdigest(),
              'followed': False}
    if '://' in value:
        try:
            url = urlsplit(value)
            if url.scheme in ('http', 'https') and url.hostname:
                result['local_value'] = urlunsplit((url.scheme, url.hostname, url.path, '', ''))
        except ValueError:
            pass
    else:
        result['local_value'] = value
    return result


def project(payload):
    facts = {
        'match_identity': _fact(payload, ['match_id'], MATCH),
        'demo_hash': _fact(payload, ['demo_checksum_sha256', 'lineage.demo_checksum_sha256'], SHA),
        'map': _fact(payload, ['lineage.map_name'], re.compile(r'de_[a-z0-9_]{1,60}')),
        'producer_build': _producer_build(payload),
        'game_build': _unknown('no_admitted_game_build_field'),
        'patch': _unknown('no_admitted_game_patch_field'),
        'origin': _fact(payload, ['lineage.metadata_source.source'],
                        re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,40}')),
        'parser_version': _fact(payload, ['parser_version', 'lineage.parser_version'], VERSION),
        'export_version': _fact(payload, ['export_format_version', 'lineage.export_format_version'], VERSION),
    }
    versions = {}
    for field in ('schema_id', 'lineage.demoinfocs_version', 'lineage.validator_version',
                  'lineage.build_identifier.status', 'lineage.build_identifier.source',
                  'lineage.metadata_source.version', 'lineage.metadata_source.queried_at'):
        value = _at(payload, field)
        if field == 'lineage.metadata_source.queried_at' and isinstance(value, str):
            try:
                valid_time = 'T' in value and datetime.fromisoformat(value.replace('Z', '+00:00')).tzinfo is not None
            except ValueError:
                valid_time = False
            if valid_time:
                versions[field] = value
        elif isinstance(value, str) and VERSION.fullmatch(value):
            versions[field] = value
    for field in ('transformation_versions', 'lineage.algorithm_versions', 'lineage.schema_versions'):
        node = _at(payload, field)
        if isinstance(node, dict):
            for key, value in node.items():
                if isinstance(key, str) and VERSION.fullmatch(key) and isinstance(value, str) and VERSION.fullmatch(value):
                    versions[f'{field}.{key}'] = value
    hashes = {}
    for field in ('configuration_hashes', 'lineage.configuration_hashes'):
        node = _at(payload, field)
        if isinstance(node, dict):
            for key, value in node.items():
                if isinstance(key, str) and VERSION.fullmatch(key) and isinstance(value, str) and SHA.fullmatch(value):
                    hashes[f'{field}.{key}'] = value
    # Different hash families are never inserted into facts.demo_hash.
    source_hash = _at(payload, 'lineage.metadata_source.checksum_sha256')
    if isinstance(source_hash, str) and SHA.fullmatch(source_hash):
        hashes['lineage.metadata_source.checksum_sha256'] = source_hash
    references = []
    for field in ('lineage.metadata_source.endpoint', 'lineage.metadata_source.source'):
        value = reference(field, _at(payload, field))
        if value:
            references.append(value)
    lineage = payload.get('lineage') if isinstance(payload.get('lineage'), dict) else {}
    flags = lineage.get('quality_flags')
    valid_flags = [f for f in flags if isinstance(f, str) and re.fullmatch(
        r'[A-Za-z0-9_.-]{1,80}:(pass|fail|warn|warning|unknown|unavailable|missing|blocked)', f)] if isinstance(flags, list) else []
    quality = {'flags': valid_flags, 'unprojected_flag_count': len(flags) - len(valid_flags) if isinstance(flags, list) else None,
               'warning_count': len(lineage['warnings']) if isinstance(lineage.get('warnings'), list) else None,
               'abstention_count': len(lineage['abstentions']) if isinstance(lineage.get('abstentions'), list) else None,
               'verification': 'declared_only'}
    return {'facts': facts, 'versions': versions, 'other_hashes': hashes,
            'references': references, 'quality': quality}


def public_projection(projection, direct_ids):
    """Redact only source content; never touch audit aliases/statuses or SHA."""
    result = copy.deepcopy(projection)
    def contains(value):
        return isinstance(value, str) and any(re.search(
            r'(?<![A-Za-z0-9_])' + re.escape(identity) + r'(?![A-Za-z0-9_])', value)
            for identity in direct_ids)
    def content(value):
        return 'local_custody' if contains(value) else value
    for name, value in result['facts'].items():
        if name == 'demo_hash':
            continue
        value['value'] = None if name == 'match_identity' else content(value['value'])
        for evidence in value['evidence']:
            evidence['value'] = 'local_custody' if name == 'match_identity' else content(evidence['value'])
    for name in ('versions', 'other_hashes'):
        values = result[name]
        result[name] = {key: (value if name == 'other_hashes' else content(value))
                        for key, value in values.items() if not contains(key)}
    result['references'] = [{key: value for key, value in ref.items() if key != 'local_value'}
                            for ref in result['references']]
    result['quality']['flags'] = [content(value) for value in result['quality']['flags']]
    return result
