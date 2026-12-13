"""General factual context selection from a validated causal player archive.

No API, tactical verdict, inferred perception or record-field reduction. The
archive remains the complete history; this bounded packet explicitly reports
what is pending. A prepared packet is not evidence of model receipt.
"""
from collections import defaultdict
from copy import deepcopy
import math

from ai_coach.interpretation.replay_player_match import ADMITTED_ACCESS, check_archive
from ai_coach.interpretation.replay_player_overview import build_overview
from ai_coach.interpretation.replay_player_transport import canonical, _rewrite_references

SCHEMA = 'stratai.player_decision_context@1'
MAX_BYTES = 32768
FAMILIES = ('own_state', 'objective', 'received_damage', 'own_actions', 'own_utility',
            'visual_information', 'sound_information', 'utility_information',
            'team_state', 'public_events', 'other_admitted')
RULES = (
    'Prepared factual subset, not confirmed model receipt or exhaustive review. '
    'Complete rows preserve source, dated availability, access and uncertainty. '
    'Own boundary states, current objective, distinct own actions and received damage '
    'from review start through the decision cut precede additional history. Latest observations are selected '
    'per source/entity/observer/access without requiring current line of sight. '
    'Latest means latest recorded evidence, not verified current enemy state. '
    'Pending records remain available knowledge in the causal archive; omission is not absence. '
    'E/R aliases are scoped to reference_scope and archive_ref; they retain the archive bindings.'
)


def _family(row):
    kind, access = row['kind'], row['access']
    if kind == 'self_damage':
        return 'received_damage'
    if access == 'own_utility_tracking':
        return 'own_utility'
    if kind == 'player_state' and access == 'self_state':
        return 'own_state'
    if kind in ('round_context', 'clock_display', 'bomb'):
        return 'objective'
    if access == 'self_action':
        return 'own_actions'
    for prefix, name in (('information_', 'visual_information'),
                         ('sound_information_', 'sound_information'),
                         ('utility_information_', 'utility_information')):
        if kind.startswith(prefix):
            return name
    if access == 'team_context_conditional':
        return 'team_state'
    if access in ('public_killfeed', 'public_or_objective_proxy', 'public_clock'):
        return 'public_events'
    return 'other_admitted'


def _dated(index, rows):
    row = rows[index]
    return row['availability_tick'], row['observation_tick'], index


def _source_key(row):
    """Group recorded origins, never unify different people or access modalities."""
    record = row['record']
    identity_fields = ('steam_id', 'observer_id', 'subject_id', 'object_id', 'projectile_id',
                       'effect_id', 'actor_id', 'victim_id', 'thrower_id', 'contact_id', 'type', 'kind')
    identity = {key: record[key] for key in identity_fields if key in record}
    if row['kind'] in ('projectiles', 'active_effects') and 'id' in record:
        identity['native_object_id'] = record['id']
    for key in ('emitter_location', 'observation'):
        if isinstance(record.get(key), dict):
            identity[key] = {field: record[key][field] for field in identity_fields if field in record[key]}
    source = record.get('source', {})
    origin = {key: source[key] for key in ('kind', 'native_source') if key in source}
    return canonical([row['kind'], row['access'], row['recipient_id'], identity, origin])


def _latest(indices, rows):
    latest = {}
    for index in indices:
        key = _source_key(rows[index])
        if key not in latest or _dated(index, rows) > _dated(latest[key], rows):
            latest[key] = index
    def priority(index):
        row = rows[index]
        # Original observations precede larger aggregate histories. Both remain
        # candidates and counted; this ordering does not change their truth.
        suffix = row['kind'].rsplit('_', 1)[-1]
        access = 1 if row['access'] in ('communication_conditional', 'team_context_conditional') else 0
        return (0 if suffix == 'observation' else 1, access,
                -row['availability_tick'], -row['observation_tick'], index)
    return sorted(latest.values(), key=priority)


def _distinct_actions(indices, rows):
    representatives, ungrouped = {}, []
    for index in indices:
        row = rows[index]
        record = row['record']
        if row['kind'] not in ('shots', 'event') or record.get('source', {}).get('kind') != 'demo_atomic_event':
            ungrouped.append(index)
            continue
        # Only alias duplicates with every remaining factual value identical
        # share one representative. Different event data must never be merged.
        key = canonical([row['access'], row['recipient_id'], row['condition'],
                         row['observation_tick'], row['availability_tick'],
                         {k: v for k, v in record.items() if k != 'id'}])
        current = representatives.get(key)
        if current is None or rows[current]['kind'] == 'event' and row['kind'] == 'shots':
            representatives[key] = index
    return sorted([*ungrouped, *representatives.values()], key=lambda i: _dated(i, rows))


def _candidates(rows, families, start):
    queues = {family: [] for family in FAMILIES}
    for family in FAMILIES:
        indices = families[family]
        if family in ('received_damage', 'own_actions'):
            indices = [i for i in indices if rows[i]['availability_tick'] >= start]
            queues[family] = (_distinct_actions(indices, rows) if family == 'own_actions'
                              else sorted(indices, key=lambda i: _dated(i, rows)))
        elif family == 'own_state':
            ordered = sorted(indices, key=lambda i: _dated(i, rows))
            if ordered:
                before = [i for i in ordered if rows[i]['availability_tick'] <= start]
                at_start = before[-1] if before else ordered[0]
                queues[family] = list(dict.fromkeys([ordered[-1], at_start]))
        elif family == 'objective':
            queues[family] = sorted(_latest(indices, rows),
                key=lambda i: ({'round_context': 0, 'bomb': 1, 'clock_display': 2}[rows[i]['kind']],
                               -rows[i]['availability_tick'], i))
        else:
            queues[family] = _latest(indices, rows)
    # Retain dated state samples at action/damage boundaries after the actual
    # sequence and diverse information sources have received their first chance.
    aligned = []
    for action in queues['own_actions']+queues['received_damage']:
        earlier = [i for i in families['own_state'] if rows[i]['availability_tick'] <= rows[action]['availability_tick']]
        if earlier:
            index = max(earlier, key=lambda i: _dated(i, rows))
            if index not in queues['own_state'] and index not in aligned:
                aligned.append(index)
    return queues, aligned


def _check_review_scope(scope, cut, first_tick=0):
    if (type(cut) is not int or not isinstance(scope, dict)
            or set(scope) != {'start_tick', 'end_tick', 'mode'}
            or any(type(scope[key]) is not int for key in ('start_tick', 'end_tick'))
            or scope['mode'] not in ('instant', 'continuation')
            or not first_tick <= scope['start_tick'] <= scope['end_tick'] <= cut
            or (scope['mode'] == 'instant') != (scope['start_tick'] == scope['end_tick'])):
        raise ValueError('review scope must be observed by this causal cut and remain inside the round')


def review_question(scope, cut):
    """Transfer the factual task, never the retrospective selection rationale."""
    _check_review_scope(scope, cut)
    focus = ('la continuación de la secuencia propia ya observada' if scope['mode'] == 'continuation'
             else 'la acción propia observada')
    return (f'Valora {focus} entre los ticks {scope["start_tick"]} y {scope["end_tick"]}. '
            f'El contexto llega hasta {cut}; cualquier propuesta debe ser ejecutable en ese corte. '
            'Distingue los hechos de la ventana de revisión del contexto posterior ya disponible. '
            'No justifiques una decisión anterior con información que apareció después. '
            'Explica qué puede evaluarse y qué sigue indeterminado. No presupongas un error: '
            'mantener o abstenerse siguen siendo resultados válidos.')


def judgment_input(active, review_scope):
    """One causal payload with prepared exposure; no credentials, network or history loading."""
    decision = build_decision_context(active, review_scope)
    payload = {key: active[key] for key in ('source_alias', 'participant_ref', 'round', 'cut_tick', 'target_label')}
    payload.update(review_scope=deepcopy(review_scope), review_question=review_question(review_scope, active['cut_tick']),
                   current_causal_partial_overview=build_overview(active), decision_context=decision)
    exposure = {(active['round'], eid): active['archive_sha256'] for eid in decision['prepared_evidence_ids']}
    return payload, exposure


def build_decision_context(active, review_scope, max_bytes=MAX_BYTES):
    """Prepare complete original rows within 1,024..32,768 canonical UTF-8 bytes.

    Prepared IDs never confirm receipt; consumers track successful delivery separately.
    History and pending candidates remain retrievable by archive-scoped E IDs.
    """
    if type(max_bytes) is not int or not 1024 <= max_bytes <= MAX_BYTES:
        raise ValueError('decision context byte budget must be between 1024 and 32768')
    check_archive(active)
    packet = active['context']['model_input']
    if packet['purpose'] != 'judgment' or packet.get('target_life', {}).get('can_act') is not True:
        raise ValueError('fresh causal judgment archive with target able to act required')
    _check_review_scope(review_scope, active['cut_tick'], active['start_tick'])
    rows = packet['records']
    families = defaultdict(list)
    sources = defaultdict(list)
    for index, row in enumerate(rows):
        dates = [row.get(key) for key in ('observation_tick', 'availability_tick')]
        if (row['recipient_id'] != active['target_label'] or row['access'] not in ADMITTED_ACCESS
                or any(type(value) not in (int, float) or not math.isfinite(value) for value in dates)
                or not dates[0] <= dates[1] <= active['cut_tick']):
            raise ValueError('source row outside individual causal admission')
        families[_family(row)].append(index)
        sources[(row['kind'], row['access'])].append(index)
    queues, aligned = _candidates(rows, families, review_scope['start_tick'])
    candidate_set = set(aligned).union(*(set(values) for values in queues.values()))
    reverse = {native: short for short, native in active['wire_bindings']['reference_aliases'].items()}
    originals = {}
    def original(index):
        if index not in originals:
            try:
                record = _rewrite_references(rows[index], lambda value: reverse[value])
            except KeyError as error:
                raise ValueError('source reference absent from validated archive bindings') from error
            record['evidence_id'] = f'E{index+1}'
            originals[index] = record
        return originals[index]

    oversized = {i for i in candidate_set if len(canonical(original(i))) > max_bytes}
    candidate_order = list(dict.fromkeys([i for family in FAMILIES for i in queues[family]]+aligned))
    metadata = {'schema_id': SCHEMA, 'selection_policy': 'factual_diversity_and_dated_context@1',
                'rules': RULES, 'source_alias': active['source_alias'], 'round': active['round'],
                'archive_ref': active['archive_sha256'], 'cut_tick': active['cut_tick'],
                'participant_ref': active['participant_ref'], 'target_label': active['target_label'],
                'person_bindings': deepcopy(active['person_bindings']), 'tick_rate': packet['tick_rate'],
                'map_reference': deepcopy(packet['map_reference']), 'source_policies': deepcopy(packet['source_policies']),
                'reference_scope': f'{active["source_alias"]}:r{active["round"]}',
                'review_scope': deepcopy(review_scope), 'exposure_status': 'prepared_not_confirmed',
                'selection_horizon': {'from_tick': review_scope['start_tick'], 'through_tick': active['cut_tick']},
                'human_perception_confirmed': False, 'summary_omissions_do_not_remove_player_knowledge': True,
                'metadata_omitted': False, 'deferred_reason': None, 'required_bytes': None}

    def result(selected):
        selected = set(selected)
        ordered = sorted(selected, key=lambda i: _dated(i, rows))
        ids = [f'E{i+1}' for i in ordered]
        pending_candidates = [i for i in candidate_order if i not in selected]
        family_coverage = {}
        for family in FAMILIES:
            available = families[family]
            if not available:
                continue
            selected_count = len(selected.intersection(available))
            candidates = candidate_set.intersection(available)
            remaining = [i for i in pending_candidates if i in candidates]
            family_coverage[family] = {'available': len(available), 'selected': selected_count,
                'pending': len(available)-selected_count, 'candidates': len(candidates),
                'pending_candidates': len(candidates-selected),
                'pending_evidence_ids_sample': [f'E{i+1}' for i in remaining[:3]]}
        coverage = {'available_records': len(rows), 'selected_records': len(ordered),
                    'pending_records': len(rows)-len(ordered), 'candidate_records': len(candidate_set),
                    'pending_candidates': len(candidate_set-selected), 'families': family_coverage,
                    'sources': {'columns': ['kind', 'access', 'available', 'selected', 'pending', 'candidates', 'pending_candidates'],
                                'rows': [[kind, access, len(indices), len(selected.intersection(indices)),
                                          len(set(indices)-selected), len(candidate_set.intersection(indices)),
                                          len(candidate_set.intersection(indices)-selected)]
                                         for (kind, access), indices in sorted(sources.items())]},
                    'pending_evidence_ids_sample': [f'E{i+1}' for i in pending_candidates[:8]],
                    'pending_sample_is_exhaustive': len(pending_candidates) <= 8 and len(rows)-len(ordered) == len(pending_candidates),
                    'oversized_record_count': len(oversized),
                    'oversized_evidence_ids_sample': [f'E{i+1}' for i in sorted(oversized)[:8]],
                    'exhaustive_review_verified': False,
                    'pending_records_are_not_absent_player_knowledge': True,
                    'recovery': 'Use original-record lookup for this archive/round; sampled E IDs are unexposed pending references, not received originals. Other history remains queryable by kind/access and dated interval.'}
        prepared = {**deepcopy(metadata), 'records': [deepcopy(original(i)) for i in ordered],
                'prepared_evidence_ids': ids, 'coverage': coverage,
                'status': 'complete' if len(ordered) == len(rows) else 'partial'}
        if not selected and candidate_set:
            prepared.update(status='deferred', deferred_reason='complete_originals_exceed_remaining_budget')
        return prepared

    empty = result(set())
    base_bytes = len(canonical(empty))
    if base_bytes > max_bytes:
        deferred = {key: deepcopy(metadata[key]) for key in ('schema_id', 'round', 'archive_ref', 'cut_tick',
                    'participant_ref', 'target_label', 'reference_scope', 'review_scope', 'exposure_status')}
        deferred.update(status='deferred', deferred_reason='metadata_exceeds_budget', metadata_omitted=True,
                        required_bytes=base_bytes, records=[], prepared_evidence_ids=[],
                        coverage={'available_records': len(rows), 'selected_records': 0,
                                  'pending_records': len(rows), 'candidate_records': len(candidate_set),
                                  'pending_candidates': len(candidate_set), 'exhaustive_review_verified': False})
        if len(canonical(deferred)) > max_bytes:
            raise ValueError('minimal causal recovery metadata exceeds configured budget')
        return deferred

    selected = set()
    current_bytes = base_bytes
    def admit(index, allowance=None):
        nonlocal current_bytes
        if index in selected:
            return True
        proposal = result(selected | {index})
        size = len(canonical(proposal))
        if size <= max_bytes and (allowance is None or size-current_bytes <= allowance):
            selected.add(index)
            current_bytes = size
            return True
        return False

    # Reserve a first opportunity for each factual family. A huge original is
    # deferred, never split or allowed to consume every other family's share.
    populated = [family for family in FAMILIES if queues[family]]
    share = (max_bytes-base_bytes)//max(1, len(populated))
    for family in populated:
        admit(queues[family][0], share)
    # Finish own boundaries, objective and distinct dated actions/damage before
    # additional samples of dense channels. All first-pass misses remain pending.
    for family in ('own_state', 'objective'):
        for index in queues[family]:
            admit(index)
    core = ('received_damage', 'own_actions')
    for position in range(max((len(queues[family]) for family in core), default=0)):
        for family in core:
            if position < len(queues[family]):
                admit(queues[family][position])
    remaining_families = [family for family in FAMILIES if family not in ('own_state', 'objective', *core)]
    for position in range(max((len(queues[family]) for family in remaining_families), default=0)):
        for family in remaining_families:
            if position < len(queues[family]):
                admit(queues[family][position])
    for index in aligned:
        admit(index)
    final = result(selected)
    assert len(canonical(final)) <= max_bytes
    return final
