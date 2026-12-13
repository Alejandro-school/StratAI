"""Separate known-development source planning from independent evaluation gates.

This assessment selects metadata candidates for a bounded development scope.
It authorizes no parsing, episode selection, split or access to reserved cases.
"""
import re


def assess_preparation(evidence):
    if not isinstance(evidence, dict) or evidence.get('report_format') != 'stratai.b3_new_evidence_reconciliation@1':
        raise ValueError('reconciled source evidence required')
    rows = evidence.get('components')
    if not isinstance(rows, list): raise ValueError('component list required')
    components, seen = [], set()
    for source in rows:
        if not isinstance(source, dict): raise ValueError('component object required')
        alias = source.get('alias')
        if not isinstance(alias, str) or not re.fullmatch(r'C[0-9]{3}', alias) or alias in seen:
            raise ValueError('unique opaque component aliases required')
        seen.add(alias)
        blockers = []
        if source.get('identity_status') != 'accredited': blockers.append('identity_not_accredited')
        if source.get('physical_anchor') is not True: blockers.append('physical_anchor_not_accredited')
        if source.get('quarantined') is not False: blockers.append('quarantined_evidence')
        map_fact = source.get('map') or {}
        if not isinstance(map_fact, dict): raise ValueError('map fact object required')
        if map_fact.get('status') != 'known' or map_fact.get('value') != 'de_mirage':
            blockers.append('mirage_not_accredited')
        if source.get('exposure_status') != 'known_development': blockers.append('not_known_development')
        components.append({'component': alias, 'source_blockers': blockers,
            'development_scope_candidate': not blockers,
            'conditional_checks': ['geometry_and_version_compatibility', 'evaluation_overlap_design']})
    candidates = [c['component'] for c in components if c['development_scope_candidate']]
    gate = evidence.get('gate')
    reported_gate = gate if isinstance(gate, str) and gate in ('blocked', 'ready', 'unknown', 'not_accredited') else 'unknown'
    return {'report_format': 'stratai.source_preparation_readiness@1',
        'development_scope': {'status': 'candidate_available' if candidates else 'no_candidate_accredited',
                              'components': candidates, 'purpose': 'known_development_diagnostic'},
        'independent_evaluation': {'status': 'not_established_by_this_assessment',
            'reported_gate': reported_gate,
            'requested_new_lot': {'development': 12, 'validation': 6, 'test': 12, 'total': 30},
            'requirements': ['unexposed_sources_and_duplicates_controlled', 'independent_human_review_and_custody',
                             'overlap_design_and_task_specific_compatibility', 'causal_episode_validation']},
        'components': components, 'execution_authorized': False, 'split_created': False,
        'custody_appointments': [], 'causal_episode_validated': False,
        'limitations': ['Metadata candidates do not establish parseability, replay or causal episode sufficiency',
            'Unknown patch limits dependent geometry/version claims, not every metadata operation',
            'Unknown organization/series requires applicable overlap controls, not a universal development veto',
            'Known development never counts among the thirty new diagnostic matches']}
