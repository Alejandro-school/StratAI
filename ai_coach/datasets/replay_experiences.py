"""Validate development-only T0/T1 artifacts using the existing replay reader.

Selection and future frontier metadata stay outside the two causal packets.
This module neither calls a model nor creates training examples or splits.
"""
from collections import Counter
import hashlib
import json

from ai_coach.interpretation.replay_contextual_reading import ContextualReadingSession
from ai_coach.support.anchors import require

FORMAT = 'stratai.replay_development_experiences@1'
PACKET_KEYS = {'schema_id', 'map_name', 'place_reference_id', 'side', 'tick_rate',
               'start_tick', 'cut_tick', 'views'}


def _priority(seed, row):
    data = json.dumps([seed, row['round'], row['start_tick'], row['cut_tick']],
                      separators=(',', ':'), ensure_ascii=False).encode()
    return hashlib.sha256(data).hexdigest()


def _session(packet):
    require(set(packet) == PACKET_KEYS and packet['schema_id'] == 'stratai.replay_context_input@9',
            'causal packet fields differ; custody/frontier metadata forbidden')
    session = ContextualReadingSession(packet)
    receipt = session.receipt()
    require(not any(receipt[k] for k in ('training_allowed', 'product_supported', 'independent_evaluation')),
            'reader eligibility flags changed')
    consultation = session.consultation()
    indices = consultation.available_indices('history')
    queried = indices[len(indices) // 2] if indices else None
    if queried is not None:
        require(consultation.query(queried, 'history') is not None, 'history unavailable')
    return {'receipt': receipt, 'views': len(session._archive), 'history_query_index': queried,
            'fact_history_hashes': [hashlib.sha256(json.dumps(row, sort_keys=True,
                separators=(',', ':'), ensure_ascii=False).encode()).hexdigest() for row in session._archive],
            'facts_by_key': dict(Counter(f['key'] for row in session._archive for f in row)),
            'facts_by_status': dict(Counter(f['status'] for row in session._archive for f in row))}


def _check_signal_witness(signal, t0, t1):
    require(t1 is not None, 'observable signal witness missing')
    first, last = t0['views'][-1], t1['views'][-1]
    tick, available = signal['tick'], signal['availability_tick']
    kind = signal['kind']
    if kind == 'kill':
        previous = {e['id'] for v in t0['views'] for e in v['events']}
        valid = signal.get('id') not in previous and any(e['type'] == 'kill'
            and e['id'] == signal.get('id') and e['tick'] == tick and e['availability_tick'] == available
            for e in last['events'])
    elif kind == 'utility_received':
        previous = {o['object_id'] for v in t0['views'] for o in v['utility_information']['observations']}
        valid = signal.get('id') not in previous and any(o['id'] == signal.get('observation_id')
            and o['object_id'] == signal.get('id') and o['observation_tick'] == tick
            and o['availability_tick'] == available and o['recipients']
            for o in last['utility_information']['observations'])
    elif kind == 'own_life_change':
        def lives(packet, through):
            return {str(p['steam_id']): p for v in packet['views'] if v['tick'] <= through for p in v['frame']['players']
                    if p['team'] == 'T' and type(p['alive']) is bool}
        basis = signal.get('basis_tick', t1['views'][-2]['tick'])
        require(type(basis) is int and basis < t1['cut_tick'], 'life signal witness date differs')
        require(any(v['tick'] == basis for v in t1['views']), 'life signal witness view missing')
        before = lives(t1, basis).get(signal.get('id'))
        after = lives(t1, t1['cut_tick']).get(signal.get('id'))
        valid = bool(before and after and before['alive'] != after['alive']
            and ('previous_observation_tick' not in signal or before['observation_tick'] == signal['previous_observation_tick'])
            and before['alive'] is signal.get('previous_alive') and after['alive'] is signal.get('alive')
            and after['observation_tick'] == tick and after['availability_tick'] == available)
    elif kind == 'objective_change':
        states = {'carried', 'dropped', 'planting', 'planted', 'defusing', 'resolved'}
        basis = signal.get('basis_tick')
        require(basis is None or (type(basis) is int and basis < t1['cut_tick']), 'objective signal witness date differs')
        previous = [v['frame'].get('bomb') for v in t1['views'] if v['tick'] < t1['cut_tick']
                    and (basis is None or v['tick'] == basis)]
        before = next((b for b in reversed(previous) if b and b['state'] in states
                       and ('basis_observation_tick' not in signal or b['observation_tick'] == signal['basis_observation_tick'])
                       and ('basis_availability_tick' not in signal or b['availability_tick'] == signal['basis_availability_tick'])), None)
        after = last['frame'].get('bomb')
        valid = bool(before and after and before['state'] in states and after['state'] in states
            and (before['state'], before.get('carrier_id'), before['objective_phase'])
            != (after['state'], after.get('carrier_id'), after['objective_phase'])
            and after['observation_tick'] == tick and after['availability_tick'] == available)
        c0, c1 = first['frame']['round_context'], last['frame']['round_context']
        valid = valid or (c0['phase'] == 'preplant' and c1['phase'] == 'planted'
                         and c1['observation_tick'] == tick and c1['availability_tick'] == available)
    else:
        valid = False
    require(bool(valid), 'observable signal witness differs from causal packet')


def validate_experiences(manifest, t0=None, t1=None):
    """Return technical receipts, never interpretations or model-facing selection data."""
    require(manifest.get('format') == FORMAT and manifest.get('development_only') is True,
            'development experience format differs')
    require(all(manifest.get(k) is False for k in ('training_allowed', 'product_supported', 'independent_evaluation')),
            'development flags differ')
    rows, selection = manifest['candidates'], manifest['selection']
    require(isinstance(rows, list) and len(rows) <= 4096, 'candidate limit exceeded')
    pool = [row for row in rows if row['eligible'] is True]
    require(all(type(row['eligible']) is bool for row in rows), 'invalid eligibility')
    require(len({(r['round'], r['start_tick'], r['cut_tick']) for r in pool}) == len(pool),
            'duplicate eligible effective cut')
    require(selection['algorithm'] == 'sha256_seed_round_start_cut_min_v1'
            and isinstance(selection['seed'], str) and 0 < len(selection['seed']) <= 256,
            'selection configuration differs')
    require(selection['population'] == len(pool)
            and selection['probability'] == (1 / len(pool) if pool else None), 'selection denominator differs')
    ranked = sorted(pool, key=lambda r: _priority(selection['seed'], r))
    chosen = {**ranked[0], 'priority': _priority(selection['seed'], ranked[0])} if pool else None
    require(selection['selected'] == chosen, 'seeded selection differs')
    experience = manifest['experience']
    if chosen is None:
        require(experience is None and t0 is None and t1 is None, 'empty selection gained an episode')
        return {'ok': True, 'pair_evaluable': False, 'cuts': {'T0': None, 'T1': None},
                'frontier_evidence_status': 'no_selected_candidate'}
    require(experience['T0'] == chosen and t0 is not None, 'selected T0 differs')
    require(experience['round'] == chosen['round'] and experience['round_start_tick'] == chosen['start_tick'],
            'round instance differs')
    rate, cut = t0['tick_rate'], chosen['cut_tick']
    require(type(rate) is int and rate > 0 and type(cut) is int, 'invalid ticks/rate')
    require(chosen['origin_witness_tick'] <= cut <= chosen['nominal_tick']
            and chosen['offset_ticks'] == chosen['nominal_tick'] - cut
            and chosen['nominal_tick'] >= chosen['origin_tick']
            and (chosen['nominal_tick'] - chosen['origin_tick']) % (5 * rate) == 0, 'T0 grid/frontier differs')
    require(t0['start_tick'] == chosen['start_tick'] and t0['cut_tick'] == cut, 'T0 packet frontier differs')
    last = t0['views'][-1]
    context = last['frame']['round_context']
    require(last['round'] == chosen['round'] and context['phase'] == 'preplant'
            and context['freeze_end_tick'] == chosen['origin_tick']
            and context['eligibility']['kind'] == 'bomb_objective'
            and context['eligibility']['status'] == 'observed', 'T0 eligibility differs')
    require(sum(p['team'] == 'T' and p['alive'] is True for p in last['frame']['players']) > 1,
            'T0 clutch/insufficient own survivors')
    frontier = experience['T1']
    deadline = cut + 10 * rate
    signals = frontier['signals']
    require(all(s['kind'] in ('kill', 'own_life_change', 'utility_received', 'objective_change', 'round_end')
                and type(s['tick']) is int and type(s['availability_tick']) is int
                and cut < s['availability_tick'] and s['tick'] <= s['availability_tick'] for s in signals),
            'unadmitted T1 signal')
    boundary = min([deadline, *(s['availability_tick'] for s in signals)])
    require(all(s['availability_tick'] == boundary for s in signals), 'non-tied frontier signals')
    reasons = sorted({s['kind'] for s in signals} | ({'deadline'} if boundary == deadline else set()))
    terminal = any(s['kind'] == 'round_end' for s in signals)
    effective = frontier['cut_tick']
    require(frontier['nominal_deadline_tick'] == deadline and frontier['boundary_tick'] == boundary
            and type(effective) is int and cut <= effective <= boundary
            and frontier['offset_ticks'] == boundary - effective
            and frontier['reasons'] == reasons and frontier['terminal_only'] is terminal,
            'T1 frontier differs')
    evaluable = effective > cut and not terminal
    require(frontier['pair_evaluable'] is evaluable
            and frontier['censored'] is (not evaluable or effective < boundary), 'T1 censorship differs')
    observable = bool(signals) and all(s.get('witness_tick', s['availability_tick']) <= effective for s in signals)
    require(frontier['signal_observable_at_cut'] is observable, 'signal visibility differs')
    require((t1 is not None) == evaluable, 'terminal/censored pair gained or lost a reading')
    cuts = {'T0': _session(t0), 'T1': None}
    if t1 is not None:
        require(t1['cut_tick'] == effective and t1['start_tick'] == t0['start_tick']
                and t1['tick_rate'] == rate and t1['views'][-1]['round'] == chosen['round'], 'T1 packet differs')
        require(t1['views'][:len(t0['views'])] == t0['views'], 'shared history changed or renumbered')
        require(t1['views'][-1]['frame']['round_context']['phase'] != 'ended', 'terminal outcome in model input')
        cuts['T1'] = _session(t1)
        require(cuts['T1']['fact_history_hashes'][:len(t0['views'])] == cuts['T0']['fact_history_hashes'],
                'shared history fact IDs changed')
    if observable:
        for signal in signals:
            _check_signal_witness(signal, t0, t1)
    evidence = 'external_witness_required' if signals and not observable else (
        'observable_prefix_checked' if signals else 'deadline_only')
    return {'ok': True, 'pair_evaluable': evaluable, 'cuts': cuts, 'frontier_evidence_status': evidence}
