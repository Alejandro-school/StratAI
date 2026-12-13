"""Provider-independent factual presentation for a causal team projection.

The model sees game aliases and selects evidence IDs. Native pointers and
identity rewrites remain local. This module neither evaluates tactics nor
learns weights, retrieves examples, generates advice, or calls a model.
"""
from copy import deepcopy
from hashlib import sha256
import json
import math

INPUT_VERSION = 'stratai.coach_evidence_input@1'
BINDINGS_VERSION = 'stratai.coach_evidence_bindings@1'
PERSON_FIELDS = {'steam_id', 'player_id', 'observer_id', 'subject_id', 'actor_id',
                 'victim_id', 'killer_id', 'assister_id', 'thrower_id', 'carrier_id', 'defuser_id'}
PERSON_LISTS = {'present_player_ids', 'affected_player_ids', 'observer_ids', 'recipient_ids'}
NAME_FIELDS = {'killer_name': 'killer_id', 'victim_name': 'victim_id',
               'assister_name': 'assister_id', 'actor_name': 'actor_id'}
TOP_FIELDS = {'schema_id', 'round', 'side', 'tick', 'availability_tick', 'information', 'history_policy',
              'utility_information', 'sound_information', 'place_reference_id', 'contact_policy',
              'vision_status', 'vision_reason', 'frame', 'frames', 'events', 'deaths',
              'unknown_death_positions', 'uncertainty'}


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf-8')


def _digest(value):
    return sha256(_canonical(value)).hexdigest()


def _part(value):
    return str(value).replace('~', '~0').replace('/', '~1')


def _walk(value, pointer):
    for piece in pointer.lstrip('/').split('/') if pointer else []:
        key = piece.replace('~1', '/').replace('~0', '~')
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def _without_evidence(value):
    if isinstance(value, dict):
        return {k: _without_evidence(v) for k, v in value.items() if k != '_evidence_id'}
    if isinstance(value, list):
        return [_without_evidence(v) for v in value]
    return value


def _identities(roster):
    ids, names, labels = {}, {}, {}
    for person in roster:
        if set(person) - {'player_id', 'team', 'name'}:
            raise ValueError('public identity roster only')
        native = str(person['player_id'])
        if native in ('', '0', 'None') or native in ids or person['team'] not in ('T', 'CT'):
            raise ValueError('ambiguous participant roster')
        if native.isdecimal() and len(native) >= 15:
            raise ValueError('opaque participant aliases required')
        ids[native] = person
    for side in ('T', 'CT'):
        members = [k for k, p in ids.items() if p['team'] == side]
        members.sort(key=lambda k: (0, int(k)) if k.isdecimal() else (1, k))
        if not 1 <= len(members) <= 5:
            raise ValueError('competitive roster must contain one to five per side')
        labels.update({k: f'{side}{i}' for i, k in enumerate(members, 1)})
    for native, person in ids.items():
        name = person.get('name')
        if name:
            if name in names and names[name] != native:
                raise ValueError('ambiguous source pseudonym')
            names[name] = native
    return ids, labels, names


def _check_projection(projection, rate, recent):
    if (projection.get('schema_id') not in ('stratai.team_replay_projection@13', 'stratai.team_replay_projection@14')
            or set(projection) - TOP_FIELDS or projection.get('side') not in ('T', 'CT')
            or type(projection.get('tick')) is not int or type(projection.get('round')) is not int):
        raise ValueError('admitted team projection required, without human/model additions')
    if ((projection['schema_id']=='stratai.team_replay_projection@14') != ('history_policy' in projection)
            or 'history_policy' in projection and projection['history_policy']!='all_admitted_observations'):
        raise ValueError('complete history requires explicit versioned policy')
    if any(type(n) not in (int, float) or not math.isfinite(n) or n <= 0 for n in (rate, recent)):
        raise ValueError('positive finite time units required')
    cut = projection['tick']
    for frame in [projection['frame'], *projection['frames']]:
        if type(frame.get('tick')) is not int or frame['tick'] > cut:
            raise ValueError('future or undated frame')
    for event in [*projection.get('events', []), *projection.get('deaths', [])]:
        if type(event.get('tick')) is not int or event['tick'] > cut:
            raise ValueError('future or undated event')
    def dates(node):
        if isinstance(node, dict):
            if '_evidence_id' in node:
                raise ValueError('source already contains presentation evidence')
            for key, value in node.items():
                if key in ('observation_tick', 'availability_tick') and value is not None:
                    if type(value) not in (int, float) or not math.isfinite(value) or value > cut:
                        raise ValueError('future or invalid availability')
                dates(value)
        elif isinstance(node, list):
            for value in node:
                dates(value)
    dates(projection)


def _current_and_recent(view, people, labels, cut, rate, window, complete):
    frame = view['frame']
    def dated(row):
        tick = row.get('observation_tick', row.get('tick'))
        if tick is None:
            return None
        return {'observation_tick': tick, 'availability_tick': row.get('availability_tick', tick),
                'age_seconds': (cut - tick) / rate, 'record': deepcopy(row)}
    def recent(rows):
        return [item for row in rows if (item := dated(row)) is not None and 0 <= item['age_seconds'] <= window]
    current = {'players': deepcopy(frame['players']), 'objective': deepcopy(frame.get('bomb')),
        'clock': deepcopy(frame.get('round_context')), 'confirmed_deaths': deepcopy(view.get('deaths', [])),
        'window_seconds': window, 'window_meaning': 'presentation_only_not_tactical_validity',
        'events': recent(view.get('events', [])),
        'visual_contacts': recent(view.get('information', {}).get('contacts', [])),
        'utility_observations': recent(view.get('utility_information', {}).get('observations', [])),
        'sound_observations': recent(view.get('sound_information', {}).get('observations', [])),
        'located_sounds': [], 'last_recorded_clock': None,
        'alive_counts': {'status': 'unknown_without_complete_public_death_ledger', 'counts': None, 'evidence_ids': []}}
    groups = {}
    for item in current['sound_observations']:
        row = item['record']; location = row.get('emitter_location', {})
        contact = location.get('contact_id')
        if location.get('status') != 'located' or not contact:
            continue
        tick = item['observation_tick']
        if contact not in groups or tick > groups[contact]['observation_tick']:
            groups[contact] = {'contact_id': contact, 'observation_tick': tick,
                'age_seconds': item['age_seconds'], 'current_position_status': 'unknown',
                'identity_status': 'opaque_contact_not_recognized_person',
                'enemy_count_status': 'not_a_living_enemy_census', 'observations': []}
        if tick == groups[contact]['observation_tick']:
            groups[contact]['observations'].append(item)
    for group in groups.values():
        group['observer_labels'] = sorted({i['record']['observer_id'] for i in group['observations']})
    current['located_sounds'] = sorted(groups.values(), key=lambda g: (-g['observation_tick'], g['contact_id']))
    clocks = [f for f in view['frames'] if type(f.get('time_remaining')) in (int, float)
              and math.isfinite(f['time_remaining'])]
    if clocks:
        last = max(clocks, key=lambda f: f['tick'])
        current['last_recorded_clock'] = {'status': 'historical_display_value_not_current_exact_clock',
            'value_seconds': last['time_remaining'], 'observation_tick': last['tick'],
            'age_seconds': (cut - last['tick']) / rate, 'evidence_id': last['_evidence_id']}
    if complete:
        dead = {}; evidence = set()
        rows = [*view.get('deaths', []), *frame.get('death_markers', []),
                *[e for e in view.get('events', []) if e.get('type') == 'kill']]
        teams = {labels[k]: p['team'] for k, p in people.items()}
        for row in rows:
            victim = row.get('victim_id')
            if victim not in teams:
                raise ValueError('complete public death ledger requires identified victims')
            if row.get('team', teams[victim]) != teams[victim]:
                raise ValueError('public death team disagrees with roster')
            dead[victim] = teams[victim]; evidence.add(row['_evidence_id'])
        for player in frame['players']:
            if player.get('team') == view['side'] and player.get('alive') != (player['steam_id'] not in dead):
                raise ValueError('public death completeness disagrees with own-side snapshot')
        current['alive_counts'] = {'status': 'derived_from_attested_complete_public_death_ledger',
            'counts': {side: sum(p['team'] == side for p in people.values()) - sum(t == side for t in dead.values())
                       for side in ('T', 'CT')}, 'evidence_ids': sorted(evidence)}
    return current


def build_coach_evidence(projection, roster, *, source_alias, tick_rate=64,
                         recent_seconds=5, public_deaths_complete=False, map_reference=None):
    """Return a model input and local reversible bindings, without changing source.

    ``public_deaths_complete`` is a caller attestation, not inferred from an
    empty list. A real instrument must verify it against its native public
    death ledger. The recent window controls presentation, never truth.
    """
    _check_projection(projection, tick_rate, recent_seconds)
    if type(public_deaths_complete) is not bool or not isinstance(source_alias, str) or not source_alias:
        raise ValueError('explicit scope and completeness required')
    people, labels, names = _identities(roster)
    rewrites = []
    def label(value):
        if value in (None, '', 0, '0'):
            return value
        native = str(value)
        if native not in labels:
            native = names.get(native)
        if native not in labels:
            raise ValueError('unknown participant identity')
        return labels[native]
    def changed(pointer, native, display):
        if native != display:
            rewrites.append({'pointer': pointer, 'native': native, 'display': display})
        return display
    def person_name(value, identity):
        expected = label(identity)
        if value not in (None, '') and label(value) != expected:
            raise ValueError('source name contradicts participant ID')
        return expected
    def rewrite(node, path=''):
        if isinstance(node, list):
            return [rewrite(v, path + '/' + str(i)) for i, v in enumerate(node)]
        if not isinstance(node, dict):
            return node
        result = {}
        for key, value in node.items():
            pointer = path + '/' + _part(key)
            if key in PERSON_FIELDS:
                result[key] = changed(pointer, value, label(value))
            elif key in PERSON_LISTS:
                result[key] = [changed(pointer + '/' + str(i), v, label(v)) for i, v in enumerate(value)]
            elif key in NAME_FIELDS and node.get(NAME_FIELDS[key]) not in (None, '', 0, '0'):
                result[key] = changed(pointer, value, person_name(value, node[NAME_FIELDS[key]]))
            elif key == 'name' and any(k in node for k in ('steam_id', 'victim_id', 'subject_id')):
                identity = next(node[k] for k in ('steam_id', 'victim_id', 'subject_id') if k in node)
                result[key] = changed(pointer, value, person_name(value, identity))
            else:
                result[key] = rewrite(value, pointer)
        return result
    view = rewrite(projection)
    bindings = {'schema_id': BINDINGS_VERSION, 'source_value_sha256': _digest(projection),
                'identity_rewrites': rewrites, 'evidence': {}}
    scope = [source_alias, projection['round'], projection['side'], labels]
    def register(kind, pointer, fallback_tick=None):
        native = _walk(projection, pointer); node = _walk(view, pointer)
        if not isinstance(node, dict):
            return
        date = native.get('observation_tick', native.get('tick', fallback_tick))
        eid = 'e_' + _digest([scope, kind, native, date])[:24]
        entry = bindings['evidence'].setdefault(eid, {'kind': kind, 'pointers': [],
            'native_value_sha256': _digest(native), 'display_value_sha256': _digest(_without_evidence(node)),
            'observation_tick': native.get('observation_tick', native.get('tick', fallback_tick)),
            'availability_tick': native.get('availability_tick', native.get('observation_tick', native.get('tick', fallback_tick)))})
        if entry['native_value_sha256'] != _digest(native):
            raise ValueError('evidence ID collision')
        entry['pointers'].append(pointer); node['_evidence_id'] = eid
    def rows(kind, pointer, tick=None):
        for index, _ in enumerate(_walk(view, pointer)):
            register(kind, pointer + '/' + str(index), tick)
    frame = view['frame']
    register('current_frame', '/frame', frame['tick'])
    rows('current_player', '/frame/players', frame['tick'])
    for key in ('bomb', 'round_context'):
        if key in frame:
            register(key, '/frame/' + key, frame['tick'])
    for key in ('projectiles', 'active_effects', 'shots', 'death_markers', 'last_seen_markers', 'utility_markers', 'utility_segments'):
        if key in frame:
            rows(key, '/frame/' + key, frame['tick'])
    for index, history in enumerate(view['frames']):
        path = '/frames/' + str(index)
        register('historical_frame', path, history['tick'])
        rows('historical_player', path + '/players', history['tick'])
    for key in ('information', 'sound_information', 'utility_information'):
        if key in view:
            for child in ('observations', 'contacts'):
                if child in view[key]:
                    rows(key + '_' + child, '/' + key + '/' + child)
    for key in ('events', 'deaths'):
        if key in view:
            rows(key, '/' + key)
    participants = [{'label': labels[k], 'team': p['team']} for k, p in people.items()]
    current = _current_and_recent(view, people, labels, projection['tick'], tick_rate,
                                  recent_seconds, public_deaths_complete)
    packet = {'schema_id': INPUT_VERSION, 'source_alias': source_alias, 'round': projection['round'],
              'side': projection['side'], 'cut_tick': projection['tick'], 'tick_rate': tick_rate,
              'participants': participants, 'source_representation': 'game_aliases_with_reversible_native_bindings',
              'map_reference': deepcopy(map_reference), 'source': view, 'current_and_recent': current}
    result = {'model_input': packet, 'bindings': bindings}
    bindings['model_input_sha256'] = _digest(packet)
    if restore_projection(result) != projection:
        raise ValueError('source reconstruction differs')
    return result


def restore_projection(context):
    if _digest(context['model_input']) != context['bindings']['model_input_sha256']:
        raise ValueError('model presentation changed after preparation')
    source = _without_evidence(deepcopy(context['model_input']['source']))
    for change in context['bindings']['identity_rewrites']:
        if _walk(source, change['pointer']) != change['display']:
            raise ValueError('presentation identity changed after preparation')
        parent_path, key = change['pointer'].rsplit('/', 1)
        parent = _walk(source, parent_path); key = key.replace('~1', '/').replace('~0', '~')
        if isinstance(parent, list):
            parent[int(key)] = change['native']
        else:
            parent[key] = change['native']
    if _digest(source) != context['bindings']['source_value_sha256']:
        raise ValueError('source facts changed after preparation')
    return source


def resolve_evidence_ids(context, evidence_ids, *, actor_labels=()):
    """Validate selected IDs and return code-owned source links; never repair.

    Evidence linkage and living action recipients do not approve tactical prose.
    """
    restore_projection(context)
    if len(set(evidence_ids)) != len(evidence_ids) or len(set(actor_labels)) != len(actor_labels):
        raise ValueError('duplicate evidence or actor')
    packet = context['model_input']
    alive = {p['steam_id'] for p in packet['source']['frame']['players'] if p.get('alive') and p.get('team') == packet['side']}
    if not set(actor_labels) <= alive:
        raise ValueError('only living own-side actors can receive actions')
    resolved = []
    for eid in evidence_ids:
        if eid not in context['bindings']['evidence']:
            raise ValueError('unknown evidence ID; no pointer fallback')
        entry = context['bindings']['evidence'][eid]; pointer = entry['pointers'][0]
        node = _walk(packet['source'], pointer)
        if node.get('_evidence_id') != eid or _digest(_without_evidence(node)) != entry['display_value_sha256']:
            raise ValueError('evidence record changed')
        resolved.append({'evidence_id': eid, 'kind': entry['kind'], 'source_pointer': pointer,
                         'native_value_sha256': entry['native_value_sha256'], 'record': deepcopy(node)})
    return resolved
