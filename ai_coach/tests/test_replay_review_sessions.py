"""The review instrument never unlocks later evidence without a retained original."""
import json

import pytest

from ai_coach.datasets.replay_review_sessions import start_review, seal_original, advance_review, review_evidence
from ai_coach.spatial.review.build_contextual_review_forms import _canonical
from ai_coach.tests.test_replay_experiences import episode


def source(tmp_path, packet, name):
    import hashlib
    path = tmp_path / name
    raw = _canonical(packet)
    path.write_bytes(raw)
    return path, hashlib.sha256(raw).hexdigest()


def prepared(tmp_path):
    _, t0, t1 = episode()
    p0, h0 = source(tmp_path, t0, 'input0.json')
    p1, h1 = source(tmp_path, t1, 'input1.json')
    destination = tmp_path / 'delivery'
    destination.mkdir()
    state = start_review(p0, h0, destination)
    return destination, state, p1, h1


def original(tmp_path, state, **overrides):
    record = dict(delivery_id=state['delivery_id'], stage='T0', evidence_id=state['evidence_id'],
        interpretation='Lectura sintética del control.', alternatives='', evidence='P01 en la muestra inicial.',
        limits='Historia discreta.', exposure='unknown', minutes=1,
        authored_at='2026-10-19T12:00:00Z')
    record.update(overrides)
    path = tmp_path / 'response.json'
    path.write_bytes(b'\xef\xbb\xbf' + json.dumps(record, ensure_ascii=False, indent=3).encode())
    return path


def test_protected_evidence_preserves_all_actual_history_without_prompt_examples():
    _, t0, _ = episode()
    view = review_evidence(t0)
    assert len(view['samples']) == 1
    assert any(f['key'] == 'own_player' for f in view['samples'][0]['facts'])
    assert 'bank' not in view and 'views' not in view
    assert 'source_html_sha256' not in json.dumps(view)


def test_real_causal_reader_rejects_future_or_custody_data():
    _, packet, _ = episode()
    packet['future_winner'] = 'CT'
    with pytest.raises(ValueError):
        review_evidence(packet)


def test_start_only_produces_T0_no_later_packet_or_other_review(tmp_path):
    root, state, _, _ = prepared(tmp_path)
    html = (root / 'T0/review.html').read_text(encoding='utf-8')
    assert state['stage'] == 'T0' and state['delivery_id']
    assert not (root / 'T1').exists()
    assert 'data:image/webp;base64,' in html
    assert 'bank' not in html and 'input1.json' not in html
    assert str(tmp_path) not in html


def test_T1_requires_an_original_before_creating_any_later_output(tmp_path):
    root, _, p1, h1 = prepared(tmp_path)
    with pytest.raises((ValueError, FileNotFoundError)):
        advance_review(root, p1, h1)
    assert not (root / 'T1').exists()


def test_original_bytes_are_retained_and_T1_shows_only_own_original(tmp_path):
    root, state, p1, h1 = prepared(tmp_path)
    response = original(tmp_path, state)
    receipt = seal_original(root, response, synthetic=True)
    assert (root / 'coordinator/T0-original.json').read_bytes() == response.read_bytes()
    assert receipt['response_kind'] == 'synthetic_control'
    result = advance_review(root, p1, h1)
    assert result['stage'] == 'T1'
    html = (root / 'T1/review.html').read_text(encoding='utf-8')
    assert 'Lectura sintética del control.' in html


@pytest.mark.parametrize('override', [{'stage':'T1'}, {'delivery_id':'another'}, {'evidence_id':'0'*64},
    {'interpretation':''}, {'minutes':-1}, {'exposure':'unverified_blind'}, {'extra':'hidden'}])
def test_wrong_binding_empty_or_invented_response_is_rejected(tmp_path, override):
    root, state, _, _ = prepared(tmp_path)
    with pytest.raises(ValueError):
        seal_original(root, original(tmp_path, state, **override), synthetic=True)
    assert not (root / 'coordinator/T0-receipt.json').exists()


def test_original_tampering_cannot_unlock_later_evidence(tmp_path):
    root, state, p1, h1 = prepared(tmp_path)
    seal_original(root, original(tmp_path, state), synthetic=True)
    (root / 'coordinator/T0-original.json').write_text('{}')
    with pytest.raises(ValueError):
        advance_review(root, p1, h1)
    assert not (root / 'T1').exists()


def test_original_and_stages_never_overwrite_previous_files(tmp_path):
    root, state, p1, h1 = prepared(tmp_path)
    response = original(tmp_path, state)
    seal_original(root, response, synthetic=True)
    with pytest.raises((ValueError, FileExistsError)):
        seal_original(root, response, synthetic=True)
    advance_review(root, p1, h1)
    with pytest.raises((ValueError, FileExistsError)):
        advance_review(root, p1, h1)


def test_a_changed_shared_history_is_rejected_after_original(tmp_path):
    root, state, _, _ = prepared(tmp_path)
    seal_original(root, original(tmp_path, state), synthetic=True)
    _, _, bad = episode()
    bad['views'][0]['frame']['players'][0]['money'] = 100
    p1, h1 = source(tmp_path, bad, 'bad-input.json')
    with pytest.raises(ValueError):
        advance_review(root, p1, h1)
    assert not (root / 'T1').exists()


def test_pinned_source_and_destination_guards_precede_body_reads(tmp_path):
    destination = tmp_path / 'occupied'
    destination.mkdir()
    (destination / 'keep').write_text('retained')
    with pytest.raises(ValueError):
        start_review(tmp_path / 'missing.json', '0'*64, destination)
    _, t0, _ = episode()
    p0, _ = source(tmp_path, t0, 'packet.json')
    destination = tmp_path / 'clean'
    destination.mkdir()
    with pytest.raises(ValueError):
        start_review(p0, '0'*64, destination)
    assert not list(destination.iterdir())


def test_judgement_text_is_inline_escaped_and_not_executed(tmp_path):
    root, state, p1, h1 = prepared(tmp_path)
    response = original(tmp_path, state, interpretation='</script><img src=x onerror=alert(1)>')
    seal_original(root, response, synthetic=True)
    advance_review(root, p1, h1)
    html = (root / 'T1/review.html').read_text(encoding='utf-8')
    assert '</script><img' not in html
    assert '\\u003c/script' in html


def test_all_slots_have_distinct_technical_ids_without_person_assignments(tmp_path):
    _, t0, _ = episode()
    p0, h0 = source(tmp_path, t0, 'shared-input.json')
    roots = [tmp_path / name for name in ('one', 'two')]
    for root in roots:
        root.mkdir()
    states = [start_review(p0, h0, root) for root in roots]
    assert states[0]['delivery_id'] != states[1]['delivery_id']
    assert all(s['reviewer_assigned'] is False for s in states)


def test_T1_retains_synthetic_classification_and_rechecks_prior_original(tmp_path):
    root, state, p1, h1 = prepared(tmp_path)
    initial = seal_original(root, original(tmp_path, state), synthetic=True)
    second = advance_review(root, p1, h1)
    response = original(tmp_path, second, stage='T1', prior_original_sha256=initial['original_sha256'])
    receipt = seal_original(root, response, stage='T1')
    assert receipt['response_kind'] == 'synthetic_control'


def test_T1_sealing_rejects_an_original_T0_changed_after_advancement(tmp_path):
    root, state, p1, h1 = prepared(tmp_path)
    initial = seal_original(root, original(tmp_path, state), synthetic=True)
    second = advance_review(root, p1, h1)
    response = original(tmp_path, second, stage='T1', prior_original_sha256=initial['original_sha256'])
    (root / 'coordinator/T0-original.json').write_text('{}')
    with pytest.raises(ValueError):
        seal_original(root, response, stage='T1', synthetic=True)
    assert not (root / 'coordinator/T1-original.json').exists()


def test_native_sound_coordinates_and_distances_never_enter_review_evidence():
    from ai_coach.tests.test_replay_sound_information import packet
    evidence = review_evidence(packet())
    text = json.dumps(evidence)
    assert 'sound_signal' in text
    assert 'distance_3d_units' not in text and 'profile_hash' not in text


def test_IO_reports_HTML_separately_from_JSON(tmp_path):
    root, state, _, _ = prepared(tmp_path)
    response = original(tmp_path, state)
    receipt = seal_original(root, response, synthetic=True)
    assert receipt['JSON_bytes_read'] < 20_000
    assert receipt['presentation_bytes_read'] == (root / 'T0/review.html').stat().st_size


def test_destination_identity_change_during_reading_rejects_writes(tmp_path, monkeypatch):
    import ai_coach.datasets.replay_review_sessions as module
    _, t0, _ = episode()
    packet, pin = source(tmp_path, t0, 'pinned.json')
    destination = tmp_path / 'new-delivery'
    destination.mkdir()
    actual = module.review_evidence
    def substituted(value):
        evidence = actual(value)
        retained = tmp_path / 'retained-original-destination'
        assert destination.is_relative_to(tmp_path) and retained.is_relative_to(tmp_path)
        destination.rename(retained)
        destination.mkdir()
        return evidence
    monkeypatch.setattr(module, 'review_evidence', substituted)
    with pytest.raises(ValueError):
        start_review(packet, pin, destination)
    assert not list(destination.iterdir())


def test_failed_reads_carry_their_actual_JSON_charge(tmp_path):
    _, t0, _ = episode()
    packet, _ = source(tmp_path, t0, 'pinned.json')
    destination = tmp_path / 'new-delivery'
    destination.mkdir()
    with pytest.raises(ValueError) as caught:
        start_review(packet, '0'*64, destination)
    assert caught.value.review_audit['JSON_bytes_read'] == packet.stat().st_size


@pytest.mark.parametrize('target,field,value', [('T0-state','training_allowed',True),
    ('T0-state','reviewer_assigned',True), ('T0-state','extra','unframed'),
    ('T0-receipt','training_allowed',True), ('T0-receipt','response_kind','approved_expert')])
def test_private_control_tampering_is_rejected_not_silently_inherited(tmp_path, target, field, value):
    root, state, p1, h1 = prepared(tmp_path)
    seal_original(root, original(tmp_path, state), synthetic=True)
    path = root / f'coordinator/{target}.json'
    record = json.loads(path.read_bytes())
    record[field] = value
    path.write_bytes(_canonical(record))
    with pytest.raises(ValueError):
        advance_review(root, p1, h1)
    assert not (root / 'T1').exists()


@pytest.mark.parametrize('field,value', [('map_name', 'de_ancient'), ('side', 'CT')])
def test_review_does_not_mislabel_an_unsupported_map_or_perspective(field, value):
    _, t0, _ = episode()
    t0[field] = value
    with pytest.raises(ValueError):
        review_evidence(t0)


def test_human_history_preserves_public_facts_without_spending_model_query_budget(monkeypatch):
    from ai_coach.interpretation.replay_contextual_reading import ContextualReadingSession
    from ai_coach.interpretation import context_comparison
    _, _, packet = episode((100, 104, 108, 112))
    consultation = ContextualReadingSession(packet).consultation()
    expected = [consultation.sample(index) for index in range(4)]
    monkeypatch.setattr(context_comparison, 'QUERY_BYTES', 1)
    before = _canonical(packet)
    result = review_evidence(packet)
    assert [sample['facts'] for sample in result['samples']] == expected
    assert _canonical(packet) == before
    assert context_comparison.QUERY_BYTES == 1


def test_events_follow_the_public_prefix_availability_not_just_occurrence_time():
    from ai_coach.interpretation.replay_contextual_reading import ContextualReadingSession
    _, _, packet = episode((100, 104, 108, 112))
    result = review_evidence(packet)
    for index, sample in enumerate(result['samples']):
        views = packet['views'][:index + 1]
        prefix = {**packet, 'views': views, 'cut_tick': views[-1]['tick']}
        expected = ContextualReadingSession(prefix).consultation().initial()
        assert sample['events'] == expected['events']
    assert result['samples'][-1]['events'] == result['events']


def test_save_asset_is_cryptographically_bound_to_the_delivered_HTML(tmp_path):
    import base64
    import hashlib
    root, _, _, _ = prepared(tmp_path)
    script = (root / 'T0/save.js').read_bytes()
    integrity = 'sha256-' + base64.b64encode(hashlib.sha256(script).digest()).decode()
    html = (root / 'T0/review.html').read_text(encoding='utf-8')
    assert f'src="./save.js" integrity="{integrity}"' in html
    assert "connect-src 'self'" in html
    assert 'fetch(' not in html
