"""Portable delivery keeps the verified packet and needs no local service."""
import hashlib
import json

import pytest

from ai_coach.datasets.replay_review_presentation import TEMPLATE, SAVE_SCRIPT
from ai_coach.datasets.replay_review_portable import portable_html, export_portable


def source_html():
    import base64
    packet = json.dumps({"delivery_id": "review-synthetic", "stage": "T0",
                         "evidence_id": "0" * 64, "evidence": {"samples": []}})
    integrity = base64.b64encode(hashlib.sha256(SAVE_SCRIPT.read_bytes()).digest()).decode()
    return TEMPLATE.read_text(encoding="utf-8").replace("__REVIEW_PACKET__", packet).replace(
        "__SAVE_INTEGRITY__", integrity)


def test_self_contained_no_server_and_packet_unchanged():
    source = source_html()
    result = portable_html(source)
    assert '<script src=' not in result
    assert 'reviewRequest(' not in result
    assert "connect-src 'none'" in result
    assert 'Guardar mi lectura en HTML' in result
    assert 'Guardado directo con confirmación' not in result
    packet = source.split('id="review-packet">', 1)[1].split('</script>', 1)[0]
    assert 'id="review-packet">' + packet + '</script>' in result
    assert 'id="portable-response">null</script>' in result


def test_unknown_or_altered_delivery_rejected():
    with pytest.raises(ValueError, match="plantilla"):
        portable_html(source_html().replace("function show()", "function alteredShow()"))


def test_export_pins_source_and_never_overwrites(tmp_path):
    source = tmp_path / "source.html"
    source.write_bytes(source_html().encode("utf-8"))
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    target = tmp_path / "review.html"
    with pytest.raises(ValueError, match="SHA-256"):
        export_portable(source, target, "a" * 64)
    assert not target.exists()
    export_portable(source, target, digest)
    before = target.read_bytes()
    with pytest.raises(FileExistsError):
        export_portable(source, target, digest)
    assert target.read_bytes() == before


def test_oversized_input_rejected_before_conversion():
    with pytest.raises(ValueError, match="4 MiB"):
        portable_html("a" * (4 * 1024 * 1024 + 1))
