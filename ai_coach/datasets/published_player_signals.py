"""Join dated receiver observations to a native round before local aliasing."""
from bisect import bisect_left
from collections import defaultdict
import gzip
from hashlib import sha256
from io import BytesIO
import json
import re


def _round_rows(files, path, number):
    data = files.get(path)
    if data is None:
        return
    raw = BytesIO(data)
    # A match-wide JSONL can contain millions of observations. Avoid decoding
    # unrelated rounds while still validating the parsed round number.
    selector = re.compile(rb'"round_number"\s*:\s*' + str(number).encode() + rb'\s*[,}]')
    stream = gzip.GzipFile(fileobj=raw) if path.endswith('.gz') else raw
    with stream:
        for line in stream:
            if selector.search(line):
                row = json.loads(line)
                if row['round_number'] == number:
                    yield row


def enrich_published_round(round_data, participants, verified_files):
    """Enrich an in-memory chapter from the caller's verified bundle files.

    A missing sidecar supplies no evidence. Observations of opposing players
    stay private to their own team in the downstream dated projection.
    """
    number = round_data['round']
    frames = round_data['frames']
    ticks = [frame['tick'] for frame in frames]
    if not ticks or any(a >= b for a, b in zip(ticks, ticks[1:])):
        raise ValueError('ordered nonempty native round frames required')
    states = {frame['tick']: {str(p['steam_id']): p for p in frame['players']} for frame in frames}
    ids = {p['player_id']: str(p['steam_id']) for p in participants}
    for row in _round_rows(verified_files, 'canonical/states/tactical/observed.jsonl.gz', number):
        if (row.get('schema_id') != 'stratai.tactical_physical_observation@1'
                or row.get('source') != 'replay_player_state' or row.get('status') != 'observed'
                or row.get('visibility_scope') != 'self'):
            continue
        tick = row['tick']
        join = row['join_keys']
        state = row['state']
        player = states.get(tick, {}).get(ids.get(join['subject_id']))
        if (join['observer_id'] == join['subject_id'] and row.get('availability_tick') == tick
                and player and player['alive'] and state.get('alive') is True and player['team'] == state.get('team')
                and state.get('field_availability', {}).get('is_blind') == 'observed'
                and type(state.get('is_blind')) is bool):
            player['blind_state'] = {'is_blind': state['is_blind'], 'source': 'replay_player_state',
                                     'observation_tick': tick, 'availability_tick': tick}

    areas = defaultdict(list)
    for row in _round_rows(verified_files, f'canonical/states/player_states/round_{number:03}.jsonl', number):
        if row.get('schema_id') == 'stratai.player_state@3' and row['player_id'] in ids:
            areas[row['tick']].append(row)
    last_area = {}
    dates = iter(sorted(areas))
    next_date = next(dates, None)
    for tick in ticks:
        while next_date is not None and next_date <= tick:
            for row in areas[next_date]:
                key = (ids[row['player_id']], row['side'].upper())
                last_area[key] = (next_date, row.get('area') if row['is_alive'] else None)
            next_date = next(dates, None)
        for native_id, player in states[tick].items():
            obs, area = last_area.get((native_id, player['team']), (None, None))
            if player['alive'] and area and area.lower() != 'unknown':
                player['last_nav_area'] = {'name': area, 'observation_tick': obs, 'availability_tick': obs,
                                           'source': 'canonical.player_states'}

    event_context = round_data.get('event_context', {})
    if event_context.get('schema_id') != 'stratai.replay_events@1':
        return round_data
    events = event_context['events']
    existing = {event['id'] for event in events}
    for row in _round_rows(verified_files, 'canonical/events/utility_events.jsonl', number):
        if row.get('schema_id') != 'stratai.utility_event@2' or row.get('utility_type') != 'flashbang':
            continue
        detonation = row.get('lifecycle', {}).get('detonation', {})
        tick = detonation.get('tick')
        if type(tick) is not int or tick < ticks[0] or detonation.get('status') != 'observed':
            continue
        i = bisect_left(ticks, tick)
        if i == len(ticks):
            continue
        # Published affected_players binds a callback to a projectile but has
        # no independent per-victim receipt tick. Require positive self-state
        # in the first native sample at/after detonation before admitting it.
        available = ticks[i]
        for victim in row.get('affected_players', []):
            native_id = ids.get(victim.get('player_id'))
            player = states[available].get(native_id)
            if (not player or victim.get('side', '').upper() != player['team']
                    or victim.get('player_source') != 'player_flashed' or victim.get('player_status') != 'observed'
                    or victim.get('blind_correlation') != {'status': 'observed', 'source': 'projectile_entity'}
                    or not player.get('blind_state', {}).get('is_blind')):
                continue
            token = sha256(f"{row['event_id']}/{victim['player_id']}".encode()).hexdigest()[:24]
            event_id = 'flash-effect-' + token
            if event_id not in existing:
                events.append({'id': event_id, 'type': 'player_flashed', 'tick': tick, 'availability_tick': available,
                               'source': 'player_flashed', 'victim_id': native_id, 'victim_team': player['team']})
                existing.add(event_id)
    return round_data
