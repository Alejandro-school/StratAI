"""Offline human presentation of the existing reader's protected facts only."""
import base64
import hashlib
from pathlib import Path

from ai_coach.datasets.replay_experiences import PACKET_KEYS
from ai_coach.interpretation.replay_contextual_reading import ContextualReadingSession
from ai_coach.spatial.review.build_contextual_review_forms import _inline_json, _offline_template
from ai_coach.support.anchors import require

TEMPLATE = Path(__file__).parent / 'templates/replay_review.html'
SAVE_SCRIPT = TEMPLATE.with_name('replay_review_save.js')


def review_evidence(packet):
    require(set(packet) == PACKET_KEYS and packet['schema_id'] in ('stratai.replay_context_input@9','stratai.replay_context_input@10','stratai.replay_context_input@11'),
            'protected review packet fields differ')
    session = ContextualReadingSession(packet)
    initial = session.consultation().initial()
    times = initial['sample_times_seconds']
    samples = []
    for index, seconds in enumerate(times):
        if index == len(times) - 1:
            current = initial
        else:
            # A human's timeline is not a model consultation. Read each causal
            # prefix through the same public protected reader, preserving all
            # facts/IDs without spending or resetting a model query budget.
            views = packet['views'][:index + 1]
            prefix = {**packet, 'views': views, 'cut_tick': views[-1]['tick']}
            current = ContextualReadingSession(prefix).consultation().initial()
        samples.append({'seconds': seconds, 'facts': current['situation'], 'events': current['events']})
    result = {'map': 'Mirage', 'side': 'T', 'samples': samples, 'events': initial['events'],
        'history_kind': 'discrete_samples_only', 'perception': 'calculated_not_actual_perception'}
    if 'available_knowledge_model' in initial:
        result['available_knowledge_model'] = initial['available_knowledge_model']
    return result


def render_review(evidence, *, delivery_id, stage, evidence_id, template, radar, save_script,
        previous=None, map_review=None):
    require(not evidence.get('available_knowledge_model') or map_review is None,
        'available knowledge presentation forbids legacy native map aids')
    _offline_template(template)
    require(template.count('__REVIEW_PACKET__') == 1, 'review template placeholder differs')
    require(template.count('__SAVE_INTEGRITY__') == 1, 'save integrity placeholder differs')
    packet = {'delivery_id': delivery_id, 'stage': stage, 'evidence_id': evidence_id,
        'evidence': evidence, 'previous': previous, 'map_review': map_review,
        'radar': 'data:image/webp;base64,' + base64.b64encode(radar).decode('ascii')}
    integrity = base64.b64encode(hashlib.sha256(save_script).digest()).decode('ascii')
    html = template.replace('__SAVE_INTEGRITY__', integrity).replace(
        '__REVIEW_PACKET__', _inline_json(packet)).encode('utf-8')
    require(len(html) <= 4 * 1024**2, 'review HTML limit exceeded')
    return html
