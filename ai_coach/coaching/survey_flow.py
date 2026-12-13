"""Complete factual sweep before candidate comparison and blind causal judgments."""
from copy import deepcopy
from decimal import Decimal
import time

from . import contracts
from .context import judgment_input
from .context_compiler import compile_fresh
from .evidence import batch_lookup
from .flow import Meter, run_stage, save
from .survey import build_screening_plan as build_survey_plan
from .survey_transport import restore_survey
from .survey_contracts import (
    screening_schema, validate_screening, selection_schema, validate_selection,
)


def _no_tools(*args, **kwargs):
    raise ValueError("scheduled factual screening has no discretionary lookup")


def _wire_plan(plan):
    """Retain coverage without serializing tuple-keyed local exposure maps."""
    return {key: deepcopy(value) for key, value in plan.items() if key != 'batches'} | {
        'batches': [{key: deepcopy(value) for key, value in batch.items()
                     if key not in ('prepared_exposure', 'payload', 'units', 'wire_payload')}
                    | {'unit_keys': [u['unit_key'] for u in batch['units']],
                       'payload_sha256': contracts.digest(batch['payload']),
                       'payload_bytes': len(contracts.canonical(batch['payload'])),
                       'wire_sha256': contracts.digest(batch.get('wire_payload', batch['payload'])),
                       'wire_bytes': len(contracts.canonical(batch.get('wire_payload', batch['payload']))),
                       'prepared_originals': len(batch['prepared_exposure'])}
                    for batch in plan['batches']]}


def _validate_units(plan, numbers):
    units = [unit for batch in plan['batches'] for unit in batch['units']]
    keys = [unit['unit_key'] for unit in units]
    if not keys or len(keys) != len(set(keys)) or sorted({u['round'] for u in units}) != list(numbers):
        raise ValueError('scheduled units must cover all rounds exactly without repeated parts')
    cells = {}
    for unit in units:
        cell = cells.setdefault(unit['unit_id'], [])
        cell.append(unit)
    intervals = {}
    for parts in cells.values():
        first = parts[0]
        count = first['part_count']
        if (type(count) is not int or count < 1
                or sorted(p['part_index'] for p in parts) != list(range(1, count + 1))
                or any((p['round'], p['from_tick'], p['before_tick'], p['part_count']) !=
                       (first['round'], first['from_tick'], first['before_tick'], count) for p in parts)):
            raise ValueError('all ordered parts of each temporal unit are required')
        intervals.setdefault(first['round'], []).append((first['from_tick'], first['before_tick']))
    metadata = {m['round']: m for b in plan['batches'] for m in b['payload']['round_metadata']}
    for number, spans in intervals.items():
        spans.sort()
        if (any(low >= high for low, high in spans)
                or any(left[1] != right[0] for left, right in zip(spans, spans[1:]))
                or spans[0][0] != metadata[number]['survey_from_tick']
                or spans[-1][1] != metadata[number]['survey_before_tick']):
            raise ValueError('temporal sweep contains a gap, overlap or missing boundary')
    return keys


def _collect(batch, registry, metadata):
    for item in batch['payload']['round_metadata']:
        number = item['round']
        if number in metadata and contracts.canonical(metadata[number]) != contracts.canonical(item):
            raise ValueError('round metadata changed between screening batches')
        metadata[number] = deepcopy(item)
    for unit in batch['payload']['units']:
        for row in unit['records']:
            key = (unit['round'], row['evidence_id'])
            if key in registry and contracts.canonical(registry[key]) != contracts.canonical(row):
                raise ValueError('same original changed between screening units')
            registry[key] = deepcopy(row)


def _comparison(pool, registry, metadata, source_alias, participant_ref):
    needed = set()
    for item in pool:
        candidate = item['candidate']
        ids = {candidate['decision_evidence_id'], candidate['observed_start_evidence_id'],
               candidate['observed_end_evidence_id'], *candidate['decision_support_evidence_ids'],
               *candidate['execution_observation_evidence_ids']}
        needed.update((item['round'], eid) for eid in ids)
    records, exposure = [], {}
    for number in sorted({n for n, _ in needed}):
        selected = sorted((key for key in needed if key[0] == number), key=lambda key: int(key[1][1:]))
        if any(key not in registry for key in selected):
            raise ValueError('global comparison requires retransmitting every candidate original')
        records.append({'round': number, 'metadata': deepcopy(metadata[number]),
                        'records': [deepcopy(registry[key]) for key in selected]})
        exposure.update({key: metadata[number]['archive_ref'] for key in selected})
    return {'source_alias': source_alias, 'participant_ref': participant_ref,
            'candidates': [deepcopy(item['candidate']) for item in pool],
            'candidate_evidence': records,
            'coverage': 'all scheduled units screened; original subsets, not exhaustive tactical review'}, exposure


def run_match(store, initial, destination, factory, recheck, compile_context=None,
              make_judgment_input=None, *, meter=None):
    """Visit all scheduled units before choosing up to three causal judgments."""
    # Reject caller mutations before creating a run under unapproved identity.
    # The guard repeats this after every external recheck during the run.
    store.verify_initial(initial)
    destination.mkdir()
    started = time.monotonic()
    meter = Meter() if meter is None else meter
    baseline = meter.report()
    compile_context = compile_context or (lambda n, t: compile_fresh(store, n, t))
    make_judgment_input = make_judgment_input or judgment_input
    summary = {'status': 'stopped', 'round_count': len(store.round_numbers),
        'participant_ref': store.participant_ref, 'round_indexes_present': 0,
        'screening_complete': False, 'discovery_delivered': False,
        'planned_units': [], 'confirmed_units': [], 'unresolved_units': [],
        'candidate_pool_count': 0, 'selected_moments': [], 'judgments_completed': 0,
        'planned_batches': 0, 'prepared_originals': 0,
        'execution_plan_status': 'not_planned',
        'maximum_screening_batches': contracts.MAX_SCREENING_BATCHES,
        'priorities': [], 'summary_skipped': False, 'no_retries': True,
        'analysis_status': 'not_completed', 'exhaustive_review_verified': False,
        'tactical_quality_approved': False, 'rounds_with_originals': 0,
        'rounds_index_only': list(store.round_numbers)}
    cases, pool, registry, metadata, exposed, dispositions = [], [], {}, {}, {}, []

    def guard():
        if time.monotonic() - started > 3600:
            raise TimeoutError('cooperative match deadline')
        recheck()
        store.verify_initial(initial)

    def incomplete(reason):
        summary.update(status='incomplete', analysis_status='insufficient_review',
                       empty_result_reason=reason, summary_skipped=True)

    try:
        guard()
        summary['round_indexes_present'] = len(store.round_numbers)
        plan = build_survey_plan(store)
        save(destination/'survey-plan.json', _wire_plan(plan))
        summary.update(planned_batches=len(plan['batches']),
                       prepared_originals=plan['coverage']['prepared_records'],
                       execution_plan_status='blocked')
        if plan.get('status') == 'blocked':
            incomplete('survey_packet_cannot_fit_without_omissions')
            return summary
        summary['planned_units'] = _validate_units(plan, store.round_numbers)
        batches = plan['batches']
        if not 1 <= len(batches) <= contracts.MAX_SCREENING_BATCHES:
            incomplete('complete_survey_exceeds_batch_budget')
            return summary
        bound = contracts.survey_commitment(len(batches))
        summary['planned_budget'] = bound
        # Reserve a final decision for each possible candidate plus synthesis.
        # A prior cycle is never reset to make a complete sweep appear affordable.
        minimum_calls = len(batches) + 1 + 3 + 1
        if (meter.counts + minimum_calls > contracts.CALL_CAP
                or meter.generations + minimum_calls > contracts.CALL_CAP
                or meter.held > 0
                or meter.measured + meter.held + Decimal(bound['maximum_operational_commitment_usd'])
                   > contracts.BUDGET):
            incomplete('complete_survey_exceeds_remaining_cycle_budget')
            return summary
        summary['execution_plan_status'] = 'within_local_guards_native_counts_pending'
        (destination/'screening').mkdir()
        for batch in batches:
            guard()
            wire = batch.get('wire_payload', batch['payload'])
            decoded = restore_survey(wire) if 'encoding' in wire else wire
            if contracts.canonical(decoded) != contracts.canonical(batch['payload']):
                raise ValueError('screening wire differs from prepared complete originals')
            if len(contracts.canonical(wire)) > plan['max_batch_bytes']:
                raise ValueError('screening wire exceeds configured byte cap')
            proof = {}

            def accept(value, exposure):
                checked = validate_screening(value, batch['units'], store.load, exposure)
                proof.update(checked)
                return checked

            reading, received = run_stage('screening',
                contracts.request('screening', wire, screening_schema(batch['units'])),
                destination/'screening'/batch['id'], meter, factory, _no_tools, accept, guard,
                initial_exposure=batch['prepared_exposure'], on_exposure=exposed.update)
            exposed.update(received)
            _collect(batch, registry, metadata)
            dispositions.extend(proof['dispositions'])
            summary['confirmed_units'].extend(d['unit_key'] for d in proof['dispositions'])
            summary['unresolved_units'].extend(d['unit_key'] for d in proof['dispositions']
                                               if d['status'] == 'insufficient')
            originals = {c['candidate_id']: c for c in reading['candidates']}
            for anchor in proof['candidates']:
                global_id = f"{batch['id']}/{anchor['candidate_id']}"
                candidate = deepcopy(originals[anchor['candidate_id']])
                candidate['candidate_id'] = global_id
                pool.append({**deepcopy(anchor), 'candidate_id': global_id, 'candidate': candidate})
        summary['rounds_with_originals'] = len({n for n, _ in exposed})
        summary['rounds_index_only'] = [n for n in store.round_numbers if n not in {r for r, _ in exposed}]
        summary['candidate_pool_count'] = len(pool)
        if (set(summary['confirmed_units']) != set(summary['planned_units'])
                or summary['unresolved_units'] or summary['rounds_index_only']):
            incomplete('screening_units_unresolved')
            return summary
        summary.update(screening_complete=True, discovery_delivered=True,
                       analysis_status='all_units_screened_partial_original_review')
        if not pool:
            summary.update(status='delivered', summary_skipped=True,
                empty_result_reason='no_supported_candidate_in_screened_evidence')
            return summary
        payload, comparison_exposure = _comparison(pool, registry, metadata,
                                                    store.source_alias, store.participant_ref)
        selection_proof = {}

        def accept_selection(value, exposure):
            if exposure != comparison_exposure:
                raise ValueError('candidate comparison originals were not confirmed')
            checked = validate_selection(value, pool)
            selection_proof.update(checked)
            return checked

        run_stage('selection', contracts.request('selection', payload, selection_schema(pool)),
                  destination/'selection', meter, factory, _no_tools, accept_selection, guard,
                  initial_exposure=comparison_exposure)
        anchors = selection_proof['anchors']
        summary['selected_moments'] = deepcopy(anchors)
        for ordinal, anchor in enumerate(anchors, 1):
            guard()
            remaining = contracts.CALL_CAP - max(meter.counts, meter.generations)
            turn_cap = min(2, remaining - (len(anchors) - ordinal) - 1)
            if turn_cap < 1:
                raise ValueError('cannot reserve remaining causal judgments and synthesis')
            active = compile_context(anchor['round'], anchor['cut_tick'])
            if (active['round'] != anchor['round'] or active['cut_tick'] != anchor['cut_tick']
                    or active['participant_ref'] != store.participant_ref
                    or active['source_alias'] != store.source_alias
                    or active['context']['model_input']['purpose'] != 'judgment'):
                raise ValueError('fresh causal identity differs')
            # No observed_window, execution observations or retrospective reason
            # enter the blind judgment. The replay window stays in local metadata.
            payload, prepared = make_judgment_input(active, anchor['review_scope'])
            payload['past_rounds'] = [{key: row[key] for key in ('round', 'end_tick', 'side', 'target_label')}
                for row in store.index['rounds'] if row['end_tick'] < active['start_tick']]
            case_id = f'J{ordinal:02}'
            value, _ = run_stage('judgment',
                contracts.request('judgment', payload, contracts.judgment_schema(active, case_id)),
                destination/case_id, meter, factory,
                lambda args, **options: batch_lookup(store.load, active, args, **options),
                lambda value, exposure: contracts.validate_judgment(value, active, case_id, store.load, exposure),
                guard, initial_exposure=prepared, max_turns=turn_cap)
            cases.append({'case_id': case_id, 'round': active['round'], 'cut_tick': active['cut_tick'],
                          'participant_ref': store.participant_ref, 'reading': value})
            summary['judgments_completed'] = len(cases)
        save(destination/'judged-cases.json', cases)
        if any(case['reading']['recommendations'] for case in cases):
            final, _ = run_stage('summary', contracts.request('summary',
                {'participant_ref': store.participant_ref, 'cases': cases}, contracts.summary_schema(cases)),
                destination/'priorities', meter, factory, _no_tools,
                lambda value, exposure: contracts.validate_summary(value, cases), guard)
            summary['priorities'] = final['priorities']
        else:
            summary.update(summary_skipped=True,
                           empty_result_reason='no_supported_recommendations_in_screened_evidence')
        summary['status'] = 'delivered'
    except BaseException as error:
        summary.update(failure_class=type(error).__name__, analysis_status='insufficient_review')
    finally:
        # Count only successfully confirmed generations, including when a later
        # batch fails. Prepared packets and failed sends are not exposure.
        reviewed_rounds = {number for number, _ in exposed}
        summary['rounds_with_originals'] = len(reviewed_rounds)
        summary['rounds_index_only'] = [number for number in store.round_numbers
                                        if number not in reviewed_rounds]
        summary['candidate_pool_count'] = len(pool)
        save(destination/'screening-review.json', {'dispositions': dispositions, 'candidates': pool,
             'exposure': [{'round': n, 'evidence_id': eid, 'archive_ref': ref}
                          for (n, eid), ref in sorted(exposed.items())]})
        summary['pending_units'] = sorted(set(summary['planned_units']) - set(summary['confirmed_units']))
        summary.update(seconds=time.monotonic() - started, **meter.report())
        summary.update(run_attempt_counts=meter.counts - baseline['count_attempts'],
            run_attempt_generations=meter.generations - baseline['generation_attempts'],
            run_attempt_model_cost_upper_usd=str(meter.measured - Decimal(baseline['model_cost_upper_usd'])),
            run_attempt_standard_estimate_usd=str(meter.estimate - Decimal(baseline['standard_estimate_usd'])))
        save(destination/'summary.json', summary)
    return summary
