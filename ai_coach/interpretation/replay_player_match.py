"""Match-local player identity and causal archive boundaries; no model or network."""
from copy import deepcopy
import base64
import json
import math
import re
from threading import Lock

from .replay_coach_evidence import _identities, _digest, _canonical, _walk, _without_evidence, build_coach_evidence
from .replay_player_evidence import (
    restore_player_projection, resolve_player_evidence, CONDITIONAL, ADMITTED_ACCESS, validate_record_kinds,
)
from .replay_player_transport import pack_player_input, unpack_player_input, _rewrite_references

INDEX_VERSION = 'stratai.player_match_index@1'
ARCHIVE_VERSION = 'stratai.player_match_round_archive@1'
_ADMITTED_ARCHIVES = set()
_ADMISSION_LOCK = Lock()


def index_match(replay, *, target_id, source_alias, identity_scope):
    """Index aliased native rounds without manufacturing absent player states.

    Match-global alias provenance is caller-attested and must also be pinned to
    the producer/source by the preparation manifest. This is not authentication.
    """
    if identity_scope != 'match_global':
        raise ValueError('match-global alias provenance required')
    target = str(target_id)
    if not target.isdecimal() or not 0 < int(target) < 1000 or not source_alias:
        raise ValueError('local opaque participant and source aliases required')
    rate = replay.get('metadata', {}).get('tick_rate')
    if type(rate) not in (int, float) or not math.isfinite(rate) or rate <= 0:
        raise ValueError('native tick rate required')
    rounds = replay.get('rounds')
    if not isinstance(rounds, list) or not rounds:
        raise ValueError('native rounds required')
    names = {}; seen = set(); result = []; previous_end = -1
    for raw in rounds:
        number, start, end = raw.get('round'), raw.get('start_tick'), raw.get('end_tick')
        if (any(type(n) is not int for n in (number, start, end)) or number <= 0
                or number in seen or not previous_end < start <= end):
            raise ValueError('unique ordered round epochs required')
        frames = raw.get('frames', [])
        if not frames:
            raise ValueError('round snapshots required')
        roster = [{'player_id': str(p['steam_id']), 'team': p['team'], 'name': p.get('name', '')}
                  for p in frames[0]['players']]
        people, labels, _ = _identities(roster)
        if target not in people:
            raise ValueError('protagonist absent from initial round roster')
        side = people[target]['team']
        causal_events = [e for e in raw.get('events', []) if type(e.get('tick')) is int and start <= e['tick'] <= end]
        deaths = [e['tick'] for e in causal_events if e.get('type') == 'kill'
                  and str(e.get('victim_id')) == target and e.get('victim_team') == side]
        death = min(deaths, default=None)
        gaps = []; gap = None; states = []; last_tick = start - 1
        for frame in frames:
            tick = frame.get('tick')
            if type(tick) is not int or not last_tick < tick <= end:
                raise ValueError('ordered unique native snapshot dates required')
            last_tick = tick
            players = frame.get('players', [])
            ids = [str(p['steam_id']) for p in players]
            if len(ids) != len(set(ids)):
                raise ValueError('duplicate participant in snapshot')
            for player in players:
                native = str(player['steam_id']); name = player.get('name', '')
                if native in names and names[native] != name:
                    raise ValueError('match-global participant alias changed')
                names[native] = name
            player = next((p for p in players if str(p['steam_id']) == target), None)
            if player is not None:
                if player.get('team') != side:
                    raise ValueError('participant changed side within round epoch')
                states.append((tick, player))
                if gap:
                    gaps.append(gap); gap = None
            else:
                status = 'absent_after_public_death' if death is not None and death <= tick else 'unexplained_absence'
                if gap and gap['status'] != status:
                    gaps.append(gap); gap = None
                if gap is None:
                    gap = {'first_tick': tick, 'last_tick': tick, 'frames': 0, 'status': status}
                gap.update(last_tick=tick, frames=gap['frames'] + 1)
        if gap:
            gaps.append(gap)
        result.append({'round': number, 'start_tick': start, 'end_tick': end,
            'side': side, 'target_label': labels[target], 'roster': deepcopy(roster),
            'frame_count': len(frames), 'target_sample_count': len(states),
            'first_target_tick': states[0][0], 'last_target_tick': states[-1][0],
            'public_death_tick': death, 'presence_gaps': gaps,
            'unexplained_absence_frames': sum(g['frames'] for g in gaps if g['status'] == 'unexplained_absence'),
            'events_before_start_excluded': sum(type(e.get('tick')) is int and e['tick'] < start for e in raw.get('events', []))})
        seen.add(number); previous_end = end
    return {'schema_id': INDEX_VERSION, 'source_alias': source_alias,
            'participant_ref': 'M' + target, 'target_local_id': target,
            'identity_scope': identity_scope, 'tick_rate': rate, 'rounds': result}


def _check_epoch(descriptor, cut):
    number, start, end = (descriptor.get(key) for key in ('round', 'start_tick', 'end_tick'))
    if (any(type(value) is not int for value in (number, start, end, cut))
            or number <= 0 or not 0 <= start <= cut <= end):
        raise ValueError('invalid causal round epoch binding')


def _check_roster_binding(context, descriptor, source):
    """Bind role assignment to its original team projection, including legacy.

    Team evidence IDs include the complete native-ID/role map, so reconstruction
    also detects rebinding identities absent from the projected frame. Legacy
    inputs cannot attest an unused source name; new local bindings preserve the
    full roster, including those names, without exposing it in model input.
    """
    bindings = context['bindings']
    if 'source_roster' in bindings and _canonical(bindings['source_roster']) != _canonical(descriptor['roster']):
        raise ValueError('round roster differs from original individual source roster')
    team = bindings['team_context']
    packet = team['model_input']
    current = packet['current_and_recent']
    rebuilt = build_coach_evidence(source, descriptor['roster'], source_alias=packet['source_alias'],
        tick_rate=packet['tick_rate'], recent_seconds=current['window_seconds'],
        public_deaths_complete=current['alive_counts']['status'] == 'derived_from_attested_complete_public_death_ledger',
        map_reference=packet['map_reference'])
    def stable_rewrites(value):
        changes = value['bindings']['identity_rewrites']
        if len({row['pointer'] for row in changes}) != len(changes):
            raise ValueError('duplicate native identity rewrite')
        # Object-key order changes in JSON storage; distinct source pointers
        # commute and their traversal order is not an identity fact.
        return {**value, 'bindings': {**value['bindings'],
            'identity_rewrites': sorted(changes, key=lambda row: row['pointer'])}}
    if _digest(stable_rewrites(rebuilt)) != _digest(stable_rewrites(team)):
        raise ValueError('round roster binding differs from original team source')


def archive_round(context, descriptor, *, target_id, source_sha256):
    """Bind a complete individual context to its round-local role and match identity.

    Native provenance and transport bindings remain local. The owner must pin the
    resulting archive hash in the match manifest; hashes are not authentication.
    """
    source = restore_player_projection(context)
    _check_roster_binding(context, descriptor, source)
    packet = context['model_input']; target = str(target_id)
    _check_epoch(descriptor, packet['cut_tick'])
    _, labels, _ = _identities(descriptor['roster'])
    if (not re.fullmatch(r'[a-f0-9]{64}', source_sha256) or target not in labels
            or packet['round'] != descriptor['round'] or packet['side'] != descriptor['side']
            or packet['target_label'] != labels[target] or labels[target] != descriptor['target_label']):
        raise ValueError('round identity or source binding differs')
    encoded, bindings = pack_player_input(packet)
    archive = {'schema_id': ARCHIVE_VERSION, 'participant_ref': 'M'+target,
        'source_alias': packet['source_alias'], 'source_sha256': source_sha256,
        'round': packet['round'], 'start_tick': descriptor['start_tick'], 'end_tick': descriptor['end_tick'],
        'cut_tick': packet['cut_tick'], 'target_label': packet['target_label'], 'descriptor': deepcopy(descriptor),
        'person_bindings': {label: 'M'+native for native, label in labels.items()},
        'context': context, 'wire_input': encoded, 'wire_bindings': bindings}
    archive['archive_sha256'] = _digest(archive)
    return archive


def check_archive(archive):
    if (archive.get('schema_id') != ARCHIVE_VERSION or archive.get('archive_sha256')
            != _digest({k:v for k,v in archive.items() if k != 'archive_sha256'})):
        raise ValueError('archive integrity differs')
    _check_epoch(archive['descriptor'], archive['cut_tick'])
    # Every call hashes the complete mutable value, including provenance and
    # bindings. Only an already successful validation of that exact content can
    # skip reconstruction; object identity and a caller-supplied hash cannot.
    key = archive['archive_sha256']
    with _ADMISSION_LOCK:
        if key in _ADMITTED_ARCHIVES:
            return archive
    source = restore_player_projection(archive['context'])
    _check_roster_binding(archive['context'], archive['descriptor'], source)
    packet = archive['context']['model_input']; descriptor = archive['descriptor']
    _, labels, _ = _identities(descriptor['roster'])
    people = {label:'M'+native for native,label in labels.items()}
    if (any(archive[key] != packet[key] for key in ('round', 'cut_tick', 'source_alias', 'target_label'))
            or archive['round'] != descriptor['round'] or packet['side'] != descriptor['side']
            or archive['start_tick'] != descriptor['start_tick'] or archive['end_tick'] != descriptor['end_tick']
            or archive['person_bindings'] != people or people.get(packet['target_label']) != archive['participant_ref']):
        raise ValueError('archive binding differs from causal context')
    restored = unpack_player_input(archive['wire_input'], archive['wire_bindings'])
    if _canonical(restored) != _canonical(packet):
        raise ValueError('transport bindings differ from individual context')
    with _ADMISSION_LOCK:
        if len(_ADMITTED_ARCHIVES) >= 64: _ADMITTED_ARCHIVES.clear()
        _ADMITTED_ARCHIVES.add(key)
    return archive


def _past_archive(load_archive, active, round_number):
    if type(round_number) is not int or not 0 < round_number < active['round']:
        raise ValueError('history outside causal scope')
    old = check_archive(load_archive(round_number))
    packet = old['context']['model_input']
    if (old['round'] != round_number or old['participant_ref'] != active['participant_ref']
            or old['source_alias'] != active['source_alias'] or old['end_tick'] >= active['start_tick']
            or packet['purpose'] != 'discovery' or old['cut_tick'] != old['end_tick']):
        raise ValueError('historical archive outside causal scope')
    return old


def history_page(load_archive, active, *, round_number, kinds=(), from_tick=None, through_tick=None,
                 cursor=None, limit=20, max_bytes=65536):
    """Return only admitted past evidence; filter BEFORE counts, cursor and paging.

    Availability for the human player is unchanged by whether the model requests
    this page. The legacy model_received_ids field lists prepared page contents;
    this local reader cannot confirm model receipt. New consumers use
    coaching.evidence and the stage transport receipt for confirmed exposure.
    The loader is never touched for a same/future-round request.
    """
    check_archive(active)
    if (type(round_number) is not int or not 0 < round_number < active['round']
            or any(value is not None and (type(value) is not int or value < 0 or value > active['cut_tick'])
                   for value in (from_tick, through_tick))):
        raise ValueError('history outside causal scope')
    if (type(limit) is not int or not 1 <= limit <= 100 or type(max_bytes) is not int
            or not 1 <= max_bytes <= 65536):
        raise ValueError('bounded history filters, rows and bytes required')
    validate_record_kinds(kinds)
    old = _past_archive(load_archive, active, round_number)
    packet = old['context']['model_input']
    low = 0 if from_tick is None else from_tick
    high = min(old['cut_tick'], active['cut_tick'], through_tick if through_tick is not None else old['cut_tick'])
    # Recipients, admission/modalities and dates are checked before counts or
    # pagination. A cursor never indexes unfiltered hidden/future records.
    eligible = [(i,row) for i,row in enumerate(packet['records'])
                if row['recipient_id'] == old['target_label'] and row['access'] in ADMITTED_ACCESS
                and low <= row['availability_tick'] <= high
                and row['observation_tick'] <= row['availability_tick']
                and (not kinds or row['kind'] in kinds)]
    filters = {'kinds': sorted(kinds), 'from_tick': from_tick, 'through_tick': through_tick, 'limit': limit}
    binding = _digest({'active': active['archive_sha256'], 'old': old['archive_sha256'],
                       'round': round_number, 'filters': filters, 'max_bytes': max_bytes})
    offset = 0
    if cursor is not None:
        try:
            decoded = json.loads(base64.urlsafe_b64decode(cursor.encode('ascii')))
            if (set(decoded) != {'binding', 'offset'} or decoded['binding'] != binding
                    or type(decoded['offset']) is not int or not 0 <= decoded['offset'] < len(eligible)):
                raise ValueError('cursor differs')
            offset = decoded['offset']
        except (TypeError, ValueError, UnicodeError, AttributeError) as error:
            raise ValueError('invalid or foreign history cursor') from error
    reverse = {native:short for short,native in old['wire_bindings']['reference_aliases'].items()}
    rows = []
    for index,row in eligible[offset:offset+limit]:
        rewritten = _rewrite_references(row, lambda reference: reverse[reference])
        rewritten['evidence_id'] = f'H{round_number}:E{index+1}'
        rows.append(rewritten)
    def response(selected):
        end = offset + len(selected); more = end < len(eligible)
        token = base64.urlsafe_b64encode(_canonical({'binding': binding, 'offset': end})).decode('ascii') if more else None
        return {'schema_id': 'stratai.player_match_history_page@1', 'round': round_number,
            'archive_ref': old['archive_sha256'],
            'tick_rate': packet['tick_rate'], 'source_policies': deepcopy(packet['source_policies']),
            'map_reference': deepcopy(packet['map_reference']),
            'participant_ref': old['participant_ref'], 'role_label': old['target_label'],
            'person_bindings': deepcopy(old['person_bindings']), 'reference_scope': f'{old["source_alias"]}:r{round_number}',
            'records': selected, 'model_received_ids': [r['evidence_id'] for r in selected],
            'human_perception_confirmed': False, 'player_availability_preserved': True,
            'coverage': 'requested_filter_only', 'filters': filters, 'total_for_filter': len(eligible),
            'more': more, 'next_cursor': token}
    result = response(rows)
    while rows and len(_canonical(result)) > max_bytes:
        rows.pop(); result = response(rows)
    if len(_canonical(result)) > max_bytes or not rows and eligible[offset:]:
        raise ValueError('history page bytes cannot fit a complete record')
    return result


def resolve_match_evidence(active, load_archive, evidence_ids, *, actor_label,
                           conditional_ids=(), history_exposed=None):
    """Resolve current and retrieved historical citations for a fresh judgment.

    Historical facts cannot authorize actions in their old, already ended round.
    The current actor/life gate always applies, with separate dependencies per
    claim. Exposure is to the model, not a claim about the human's perception.
    """
    check_archive(active)
    if (not evidence_ids or len(evidence_ids) > 12 or len(set(evidence_ids)) != len(evidence_ids)
            or len(set(conditional_ids)) != len(conditional_ids) or not set(conditional_ids) <= set(evidence_ids)):
        raise ValueError('distinct bounded citations and dependencies required')
    aliases = active['wire_bindings']['evidence_aliases']
    current = [eid for eid in evidence_ids if eid in aliases]
    if not current:
        raise ValueError('current decision evidence required')
    resolved = resolve_player_evidence(active['context'], [aliases[eid] for eid in current], actor_label=actor_label,
        conditional_evidence_ids=[aliases[eid] for eid in conditional_ids if eid in aliases])
    result = [dict(row, round=active['round'], participant_ref=active['participant_ref'], role_label=active['target_label'])
              for row in resolved]
    exposed = history_exposed or {}; loaded = {}
    for eid in evidence_ids:
        if eid in aliases: continue
        match = re.fullmatch(r'H([1-9][0-9]*):E([1-9][0-9]*)', eid)
        if not match: raise ValueError('unknown match citation')
        number, ordinal = map(int, match.groups())
        if number >= active['round']:
            raise ValueError('historical citation outside causal scope')
        if eid not in exposed:
            raise ValueError('historical evidence was not provided to this judgment')
        if number not in loaded: loaded[number] = _past_archive(load_archive, active, number)
        old = loaded[number]
        if exposed[eid] != old['archive_sha256']:
            raise ValueError('historical evidence not provided from this archive')
        rows = old['context']['model_input']['records']
        if not 1 <= ordinal <= len(rows): raise ValueError('unknown historical evidence')
        row = rows[ordinal-1]
        if (row['recipient_id'] != old['target_label'] or row['access'] not in ADMITTED_ACCESS
                or row['availability_tick'] > min(old['cut_tick'], active['cut_tick'])):
            raise ValueError('historical recipient or date differs')
        if row['access'] in CONDITIONAL and eid not in conditional_ids:
            raise ValueError('historical conditional evidence needs its own dependency')
        entry = old['context']['bindings']['evidence'][row['evidence_id']]
        view = old['context']['bindings']['team_context']['model_input']['source']
        native = _without_evidence(_walk(view, entry['source_pointer']))
        expected = {k:v for k,v in native.items() if (entry['select'] is None or k in entry['select']) and k not in entry['omit']}
        if (_canonical(expected) != _canonical(row['record']) or _digest(expected) != entry['record_sha256']
                or entry['access'] != row['access']):
            raise ValueError('historical evidence provenance differs')
        result.append({'evidence_id': eid, 'round': number, 'participant_ref': old['participant_ref'],
            'role_label': old['target_label'], 'source_pointer': entry['source_pointer'],
            'access': row['access'], 'record': deepcopy(row['record'])})
    return result
