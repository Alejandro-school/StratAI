"""Allowlisted B3 metadata projections, separate from episode/model inputs."""
from datetime import date, datetime
from pathlib import PureWindowsPath
import re

from ai_coach.audits.canonical_metadata import VERSION, reference as project_reference
from ai_coach.audits.source_metadata_dossier import SHA


def participants(payload):
    if payload.get('schema_id') != 'stratai.participants@1' or not isinstance(payload.get('players'), list):
        raise ValueError('participants contract required')
    players, seen = [], set()
    for row in payload['players']:
        if not isinstance(row, dict): raise ValueError('participant object required')
        steam = row.get('steam_id')
        if (not isinstance(steam, str) or not re.fullmatch(r'[1-9][0-9]{16}', steam)
                or row.get('player_id') != 'steam:' + steam or steam in seen):
            raise ValueError('unique canonical Steam/player identities required')
        seen.add(steam)
        team = row.get('team_id')
        players.append({'steam_id': steam, 'team_id': team if team in ('team_a', 'team_b') else 'unknown'})
    if not players: raise ValueError('empty participant coverage')
    return players


def dates(payload, direct_ids):
    if payload.get('schema_id') != 'stratai.match_metadata@1':
        raise ValueError('match metadata contract required')
    source = payload.get('source') if isinstance(payload.get('source'), dict) else {}
    provider = source.get('source')
    if (not isinstance(provider, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,40}', provider)
            or any(identity in provider for identity in direct_ids) or re.search(r'7656119\d{10}', provider)):
        provider = None
    value, state = payload.get('played_at'), payload.get('played_at_status')
    valid = False
    if isinstance(value, str) and len(value) <= 40:
        try:
            valid = (datetime.fromisoformat(value.replace('Z', '+00:00')).tzinfo is not None
                     if 'T' in value else len(value) == 10 and bool(date.fromisoformat(value)))
        except ValueError: pass
    declared_source = payload.get('played_at_source')
    observed = bool(state == 'observed' and valid and provider and declared_source == provider)
    conflict = (value is not None and (not valid or state == 'unavailable')
                or state == 'observed' and value is None
                or bool(provider and declared_source and declared_source != provider)
                or state not in (None, 'unavailable', 'observed'))
    status = 'known' if observed else 'contradictory' if conflict else 'unknown'
    played = {'status': status, 'value': value if observed else None, 'source': provider if observed else None}
    origin, origin_state = payload.get('origin_date'), payload.get('origin_date_status')
    derived = bool(observed and origin_state == 'derived_from_played_at' and origin == value.split('T')[0])
    origin_conflict = (origin is not None and origin_state == 'unavailable'
                       or origin_state == 'derived_from_played_at' and valid and origin != value.split('T')[0]
                       or origin_state not in (None, 'unavailable', 'derived_from_played_at'))
    origin_status = 'known' if derived else 'contradictory' if origin_conflict else 'unknown'
    return {'played_at': played, 'origin_date': {'status': origin_status, 'value': origin if derived else None,
                                                'method': 'derived_from_played_at' if derived else None},
            'origin_provider': provider, 'game_patch': {'status': 'unknown', 'value': None}}


def match_metadata(payload, direct_ids):
    projected_dates = dates(payload, direct_ids)
    source = payload.get('source') if isinstance(payload.get('source'), dict) else {}
    versions = {}
    for key, value in (('parser_version', payload.get('parser_version')),
                       ('export_format_version', payload.get('export_format_version')),
                       ('source_version', source.get('version'))):
        if (isinstance(value, str) and VERSION.fullmatch(value)
                and not re.search(r'7656119\d{10}', value) and not any(identity in value for identity in direct_ids)):
            versions[key] = value
    endpoint = project_reference('source.endpoint', source.get('endpoint'))
    if endpoint: endpoint.pop('local_value', None)
    checksum = source.get('checksum_sha256')
    return {'dates': projected_dates, 'versions': versions,
            'provenance': {'provider': projected_dates['origin_provider'],
                'declared_demo_sha256': checksum if isinstance(checksum, str) and SHA.fullmatch(checksum) else None,
                'endpoint_reference': endpoint,
                'verification': 'metadata_declaration_only'}}


def _windows(value):
    if not isinstance(value, str) or not 0 < len(value) <= 2048 or any(ord(c) < 32 for c in value):
        raise ValueError('bounded lexical reference required')
    path = PureWindowsPath(value)
    if '..' in path.parts: raise ValueError('traversing reference')
    return path


def exposure_source(payload, reference):
    """Return declared demo SHA only for an exact historical W01 input chain."""
    try:
        input_sha = reference.get('input_sha256')
        if (reference.get('case') != 'W01' or not isinstance(input_sha, str)
                or not SHA.fullmatch(input_sha)):
            return None
        root = _windows(payload.get('root'))
        capture = _windows(payload.get('capture'))
        known = _windows(reference['reference']['local_value'])
        if not root.is_absolute() or capture != root / 'capture': return None
        entries = payload.get('inventory')
        if not isinstance(entries, list): return None
        matched = [row for row in entries if isinstance(row, dict)
                   and isinstance(row.get('path'), str)
                   and _windows(row['path']) == PureWindowsPath('capture/context-inputs/W01.json')]
        if (len(matched) != 1 or root / _windows(matched[0]['path']) != known
                or not isinstance(matched[0].get('sha256'), str)
                or not SHA.fullmatch(matched[0]['sha256']) or matched[0]['sha256'] != input_sha):
            return None
        digest = payload.get('source_sha256')
        return digest if isinstance(digest, str) and SHA.fullmatch(digest) else None
    except (ValueError, KeyError, TypeError):
        return None
