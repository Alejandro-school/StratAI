"""Individual evidence lens over an admitted complete-history team projection.

No model calls or tactical selection. Collective provenance stays local; model
records carry their own receiver, date and access restriction. These restrictions
are proxy availability, never proof of attention, hearing or communication.
"""
from copy import deepcopy
import math

from .replay_coach_evidence import (
    _digest, _walk, _without_evidence, build_coach_evidence, restore_projection,
)

INPUT_VERSION = 'stratai.player_evidence_input@1'
BINDINGS_VERSION = 'stratai.player_evidence_bindings@1'
CONDITIONAL = {'communication_conditional', 'team_context_conditional'}
ADMITTED_ACCESS = frozenset({'self_state', 'self_action', 'own_utility_tracking', 'individual_proxy',
    'communication_conditional', 'team_context_conditional', 'public_killfeed',
    'public_clock', 'public_or_objective_proxy'})
RECORD_KINDS = frozenset({'player_state', 'bomb', 'round_context', 'clock_display', 'projectiles',
    'active_effects', 'shots', 'event', 'self_damage', 'death_context',
    *(channel+'_'+suffix for channel in ('information', 'sound_information', 'utility_information')
      for suffix in ('observation', 'contacts', 'objects', 'segments', 'launcher_estimates'))})
PUBLIC_KILL_FIELDS = ['id', 'type', 'tick', 'availability_tick', 'lane', 'label', 'victim_id',
                      'victim_name', 'victim_team', 'killer_id', 'killer_name', 'killer_team',
                      'weapon', 'knowledge', 'source']


def validate_record_kinds(kinds):
    """Reject misspelled kinds without confusing a supported absent type with it."""
    if (not isinstance(kinds, (list, tuple)) or len(kinds) > 32
            or any(not isinstance(kind, str) or kind not in RECORD_KINDS for kind in kinds)
            or len(set(kinds)) != len(kinds)):
        raise ValueError('bounded distinct known record kinds required; access is a separate filter')


def _death_ticks(view, target):
    rows = [*view.get('deaths', []), *view['frame'].get('death_markers', []),
            *(e for e in view.get('events', []) if e.get('type') == 'kill')]
    return [r['tick'] for r in rows if r.get('victim_id') == target and r['tick'] <= view['tick']]


def _observed_by(row, target):
    """An admitted own witness remains valid after another observer in the list."""
    if 'observations' not in row:
        return row.get('observation', {}).get('observer_id') == target
    witnesses = row['observations']
    if not isinstance(witnesses, list) or not witnesses or any(not isinstance(w, dict) for w in witnesses):
        raise ValueError('nonempty admitted event observations required')
    return any(witness.get('observer_id') == target for witness in witnesses)


def build_player_evidence(projection, roster, *, target_player_id, source_alias,
                          purpose='judgment', tick_rate=64, public_deaths_complete=False,
                          map_reference=None):
    """Build an opt-in individual packet, with the original context kept local.

    @14 is required: a terminal collection of latest observations is insufficient
    for autonomous discovery. A judgment must be built afresh at its causal cut,
    never by filtering a discovery result. Completeness remains caller-attested.
    """
    if projection.get('schema_id') != 'stratai.team_replay_projection@14':
        raise ValueError('complete-history projection @14 required')
    if purpose not in ('discovery', 'judgment'):
        raise ValueError('explicit discovery or judgment purpose required')
    context = build_coach_evidence(projection, roster, source_alias=source_alias,
        tick_rate=tick_rate, public_deaths_complete=public_deaths_complete, map_reference=map_reference)
    native = str(target_player_id)
    rewrites = context['bindings']['identity_rewrites']
    target = next((r['display'] for r in rewrites
                   if r['pointer'].endswith('/steam_id') and str(r['native']) == native), None)
    result = _individual_context(context, target, purpose)
    # Local provenance only; do not send native roster aliases to the model.
    # Legacy bindings remain readable through their existing source rewrites.
    result['bindings']['source_roster'] = deepcopy(roster)
    return result


def _individual_context(context, target, purpose):
    """Single source of truth for the individual lens and its provenance.

    Both production and admission derive the same complete packet from the
    admitted team context. Stored hashes cannot legitimize altered facts,
    wrappers, permissions, dates or omitted history.
    """
    if purpose not in ('discovery', 'judgment'):
        raise ValueError('explicit individual discovery or judgment purpose required')
    source_alias = context['model_input']['source_alias']
    tick_rate = context['model_input']['tick_rate']
    map_reference = context['model_input']['map_reference']
    view = context['model_input']['source']; side = view['side']; cut = view['tick']
    current = next((p for p in view['frame']['players'] if p.get('steam_id') == target
                    and p.get('team') == side), None)
    absent_after_public_death = purpose == 'discovery' and current is None and any(
        event.get('type') == 'kill' and event.get('victim_id') == target
        and event.get('knowledge') == 'public_killfeed' and event['tick'] <= cut
        for event in view.get('events', []))
    if target is None or current is None and not absent_after_public_death:
        raise ValueError('target must be present on the projected own side')
    bindings = {'schema_id': BINDINGS_VERSION, 'team_context': context, 'evidence': {}, 'excluded': []}
    records = []

    def add(kind, pointer, access, *, tick=None, available=None, condition='', select=None, omit=()):
        original = _without_evidence(_walk(view, pointer))
        record = {k: v for k, v in original.items() if (select is None or k in select) and k not in omit}
        observed = record.get('observation_tick', record.get('tick', tick))
        availability = available if available is not None else record.get('availability_tick', observed)
        if any(type(n) not in (int, float) or not math.isfinite(n) or n > cut for n in (observed, availability)):
            raise ValueError('individual record requires causal source and receiver dates')
        if availability < observed:
            raise ValueError('availability precedes observation')
        if access in CONDITIONAL and not condition:
            raise ValueError('conditional context requires an explicit restriction')
        wrapper = {'kind': kind, 'access': access, 'recipient_id': target,
                   'observation_tick': observed, 'availability_tick': availability,
                   'condition': condition, 'record': record}
        eid = 'p_' + _digest([source_alias, view['round'], side, target, wrapper])[:24]
        if eid not in bindings['evidence']:
            records.append({'evidence_id': eid, **deepcopy(wrapper)})
            bindings['evidence'][eid] = {'source_pointer': pointer, 'select': select,
                'omit': list(omit), 'record_sha256': _digest(record), 'access': access}
        return eid

    def collective(kind, pointer, tick=None):
        return add(kind, pointer, 'team_context_conditional', tick=tick,
            condition='Collective admitted team context; not automatic individual knowledge. '
                      'Use only conditionally on a justified observation, HUD source or communication.')

    # Do not expose aggregate frames as evidence: they mix sources/receivers.
    # Keep all own-side snapshots as context, but only the target is self-state.
    clock_rows = []
    for path, frame in [*(('/frames/' + str(i), f) for i, f in enumerate(view['frames'])), ('/frame', view['frame'])]:
        when = frame['tick']
        for i, player in enumerate(frame['players']):
            pointer = path + '/players/' + str(i)
            if player['steam_id'] == target:
                add('player_state', pointer, 'self_state', tick=when)
            else:
                collective('player_state', pointer, when)
        for key in ('bomb', 'round_context'):
            if isinstance(frame.get(key), dict):
                add(key, path + '/' + key, 'public_or_objective_proxy', tick=when)
        if type(frame.get('time_remaining')) in (int, float) and math.isfinite(frame['time_remaining']):
            eid = add('clock_display', path, 'public_clock', tick=when, select=['tick', 'time_remaining'])
            clock_rows.append((when, frame['time_remaining'], eid))
        for key in ('projectiles', 'active_effects', 'shots'):
            for i, row in enumerate(frame.get(key, [])):
                pointer = path + '/' + key + '/' + str(i)
                if row.get('thrower_id') == target:
                    add(key, pointer, 'own_utility_tracking', tick=when,
                        condition='IC100 admitted own utility tracking, including outside current vision; '
                                  'native proxy, not confirmed visual perception or tactical effect.')
                elif row.get('actor_id') == target:
                    add(key, pointer, 'self_action', tick=when)
                else:
                    collective(key, pointer, when)

    for i, row in enumerate(view.get('events', [])):
        pointer = '/events/' + str(i); kind = row.get('type', '')
        if kind == 'kill' and row.get('knowledge') == 'public_killfeed':
            add('event', pointer, 'public_killfeed', select=PUBLIC_KILL_FIELDS)
        elif kind in ('bomb_plant', 'bomb_defuse', 'bomb_explode'):
            add('event', pointer, 'public_or_objective_proxy')
        elif kind.startswith('bomb_') and row.get('player_id') == target:
            add('event', pointer, 'self_action')
        elif kind == 'player_flashed':
            fields = ['id', 'type', 'tick', 'availability_tick', 'source', 'victim_id', 'victim_team']
            if row.get('victim_id') == target:
                add('event', pointer, 'self_state', select=fields)
            elif row.get('victim_team') == side:
                add('event', pointer, 'communication_conditional', select=fields,
                    condition='The affected teammate would have to communicate the effect; receipt is unknown.')
        elif kind == 'player_hurt' and row.get('victim_id') == target:
            # A teammate's visual observation can have supplied the attacker
            # fields in the team packet. Receiving damage alone does not admit
            # those fields as the target's own knowledge.
            direct = _observed_by(row, target)
            own = row.get('actor_id') == target
            omit = () if direct or own else ('actor_id', 'actor_team', 'weapon', 'observation',
                                            *(('observations',) if 'observations' in row else ()))
            add('self_damage', pointer, 'self_state', omit=omit)
            if omit and any(k in row for k in omit):
                collective('event', pointer)
        elif row.get('actor_id') == target:
            add('event', pointer, 'self_action')
        elif _observed_by(row, target):
            add('event', pointer, 'individual_proxy')
        else:
            collective('event', pointer)

    for i, row in enumerate(view.get('deaths', [])):
        # Kill-feed facts are above. The team death marker can additionally carry
        # a position supplied by simulated communication; keep that conditional.
        collective('death_context', '/deaths/' + str(i), row['tick'])

    for channel in ('information', 'sound_information', 'utility_information'):
        data = view.get(channel, {}); origins = {}
        for i, row in enumerate(data.get('observations', [])):
            if row['id'] in origins:
                raise ValueError('ambiguous observation ID')
            origins[row['id']] = row
            pointer = '/' + channel + '/observations/' + str(i)
            receiver = next((r for r in row.get('recipients', []) if r.get('player_id') == target), None)
            if receiver is None:
                bindings['excluded'].append({'source_pointer': pointer, 'reason': 'target_not_an_admitted_recipient'})
                continue
            if type(receiver.get('availability_tick')) is not int:
                raise ValueError('explicit receiver availability required')
            direct = row.get('observer_id') == target
            add(channel + '_observation', pointer, 'individual_proxy' if direct else 'communication_conditional',
                available=receiver.get('availability_tick'),
                condition=('Proxy availability does not prove perception, attention or hearing.' if direct else
                           'Requires the originating teammate to communicate this observation to the target; receipt unconfirmed.'))
        for key in ('contacts', 'objects', 'segments', 'launcher_estimates'):
            for i, row in enumerate(data.get(key, [])):
                refs = row.get('observation_ids', [])
                witnesses = [origins.get(ref) for ref in refs]
                pointer = '/' + channel + '/' + key + '/' + str(i)
                receivers = [next((r for r in w.get('recipients', []) if r.get('player_id') == target), None)
                             if w else None for w in witnesses]
                if not witnesses or not all(receivers):
                    bindings['excluded'].append({'source_pointer': pointer, 'reason': 'derived_basis_not_admitted_to_target'})
                    continue
                if any(type(r.get('availability_tick')) is not int for r in receivers):
                    raise ValueError('explicit derived receiver availability required')
                direct = all(w['observer_id'] == target for w in witnesses)
                when = max(w['observation_tick'] for w in witnesses)
                available = max(r['availability_tick'] for r in receivers)
                add(channel + '_' + key, pointer, 'individual_proxy' if direct else 'communication_conditional',
                    tick=when, available=available,
                    condition=('Derived from admitted individual proxies; not exact current enemy state.' if direct else
                               'The combined estimate depends on possible teammate communication; receipt unconfirmed.'))

    deaths = _death_ticks(view, target)
    life = {'snapshot_alive': current.get('alive') if current else None, 'snapshot_tick': view['frame']['tick'],
            'public_death_tick': min(deaths, default=None),
            'can_act': current is not None and current.get('alive') is True and not deaths}
    if absent_after_public_death:
        life['presence_status'] = 'absent_after_public_death'
    last = max(clock_rows, default=None, key=lambda r: r[0])
    packet = {'schema_id': INPUT_VERSION, 'purpose': purpose, 'source_alias': source_alias,
        'round': view['round'], 'side': side, 'cut_tick': cut, 'tick_rate': tick_rate,
        'target_label': target, 'target_life': life, 'participants': deepcopy(context['model_input']['participants']),
        'map_reference': deepcopy(map_reference), 'records': records,
        'alive_counts': deepcopy(context['model_input']['current_and_recent']['alive_counts']),
        'last_recorded_clock': None if last is None else {'value_seconds': last[1], 'observation_tick': last[0],
            'age_seconds': (cut-last[0])/tick_rate, 'evidence_id': last[2],
            'status': 'historical_display_not_current_exact'},
        'source_policies': {'history_policy': view['history_policy'],
            'uncertainty': deepcopy(view.get('uncertainty', {})),
            'channels': {key: {k: deepcopy(v) for k, v in view.get(key, {}).items()
                if k not in ('observations', 'contacts', 'objects', 'segments', 'launcher_estimates',
                             'by_player', 'known_team_players')}
                for key in ('information', 'sound_information', 'utility_information')},
            'individual_availability_is_not_confirmed_perception': True,
            'team_state_is_not_automatic_individual_knowledge': True,
            'contact_ids_are_not_recognized_opponents': True,
            'discovery_is_retrospective_judgments_require_fresh_causal_projection': True}}
    # Counts are public derived facts, but collective evidence IDs are not
    # accepted as citations in the individual namespace.
    packet['alive_counts'].pop('evidence_ids', None)
    bindings['model_input_sha256'] = _digest(packet)
    return {'model_input': packet, 'bindings': bindings}


def restore_player_projection(context):
    if context['bindings'].get('schema_id') != BINDINGS_VERSION or context['model_input'].get('schema_id') != INPUT_VERSION:
        raise ValueError('individual evidence contract required')
    if _digest(context['model_input']) != context['bindings']['model_input_sha256']:
        raise ValueError('individual presentation changed after preparation')
    team = context['bindings']['team_context']
    source = restore_projection(team)
    packet = context['model_input']
    expected = _individual_context(team, packet['target_label'], packet['purpose'])
    if (_digest(expected['model_input']) != _digest(packet)
            or any(expected['bindings'][key] != context['bindings'][key]
                   for key in ('evidence', 'excluded'))):
        raise ValueError('individual facts, admission or provenance differ from the admitted source')
    return source


def resolve_player_candidates(context, anchor_evidence_ids):
    """Resolve at most two autonomous anchors, without passing rationale to judgments.

    The caller must reconstruct a new causal projection for each returned cut.
    Discovery can see the later round; this function does not certify its prose.
    """
    restore_player_projection(context); packet = context['model_input']
    if packet['purpose'] != 'discovery':
        raise ValueError('retrospective discovery input required')
    if len(anchor_evidence_ids) > 2 or len(set(anchor_evidence_ids)) != len(anchor_evidence_ids):
        raise ValueError('zero to two distinct autonomous anchors required')
    rows = {r['evidence_id']: r for r in packet['records']}
    view = context['bindings']['team_context']['model_input']['source']; result = []
    death_ticks = _death_ticks(view, packet['target_label'])
    for eid in anchor_evidence_ids:
        row = rows.get(eid)
        if row is None or row['access'] not in ('self_state', 'self_action', 'own_utility_tracking'):
            raise ValueError('candidate anchor must belong to the protagonist')
        tick = row['availability_tick']
        frames = [f for f in view['frames'] if f['tick'] <= tick]
        latest = max(frames, key=lambda f: f['tick'], default=None)
        player = next((p for p in latest['players'] if p['steam_id'] == packet['target_label']), None) if latest else None
        if not player or player.get('alive') is not True or any(d <= tick for d in death_ticks):
            raise ValueError('candidate cut must precede the protagonists death')
        if any(c['cut_tick'] == tick for c in result):
            raise ValueError('duplicate decision cut')
        result.append({'anchor_evidence_id': eid, 'cut_tick': tick})
    return result


def resolve_player_evidence(context, evidence_ids, *, actor_label, conditional_evidence_ids=()):
    """Resolve individual citations and enforce action recipient/access restrictions.

    Declaring dependencies does not prove the prose uses them correctly. Human
    semantic review is still required. Zero recommendations is a valid output.
    """
    restore_player_projection(context); packet = context['model_input']
    if packet['purpose'] != 'judgment':
        raise ValueError('discovery context cannot authorize a causal judgment')
    if actor_label != packet['target_label']:
        raise ValueError('only the fixed protagonist can receive an action')
    if not packet['target_life']['can_act']:
        raise ValueError('the protagonist must be alive at the action cut')
    if len(set(evidence_ids)) != len(evidence_ids) or len(set(conditional_evidence_ids)) != len(conditional_evidence_ids):
        raise ValueError('duplicate evidence')
    if not set(conditional_evidence_ids) <= set(evidence_ids):
        raise ValueError('conditional evidence must be selected')
    rows = {r['evidence_id']: r for r in packet['records']}; resolved = []
    view = context['bindings']['team_context']['model_input']['source']
    for eid in evidence_ids:
        entry = context['bindings']['evidence'].get(eid); row = rows.get(eid)
        if entry is None or row is None:
            raise ValueError('unknown individual evidence ID')
        source = _without_evidence(_walk(view, entry['source_pointer']))
        expected = {k: v for k, v in source.items()
                    if (entry['select'] is None or k in entry['select']) and k not in entry['omit']}
        if _digest(expected) != entry['record_sha256'] or expected != row['record'] or entry['access'] != row['access']:
            raise ValueError('individual evidence provenance changed')
        if row['access'] in CONDITIONAL and eid not in conditional_evidence_ids:
            raise ValueError('conditional evidence must be explicitly declared')
        resolved.append({'evidence_id': eid, 'source_pointer': entry['source_pointer'],
                         'access': row['access'], 'record': deepcopy(row['record'])})
    return resolved
