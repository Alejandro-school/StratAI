from copy import deepcopy
from hashlib import sha256
import json

import pytest

from ai_coach.coaching.tempo import tempo_context
from ai_coach.coaching.tempo_requests import reading_request
from ai_coach.coaching.tempo_ranking import _references, ranking_request


def row(kind, access, tick, record, **extra):
    return dict(kind=kind, access=access, recipient_id="T1", observation_tick=tick, availability_tick=tick,
                condition="requires communication", evidence_id=f"p_{kind}_{tick}", record=record, **extra)


def packet():
    rows = [
        row("player_state", "self_state", t, dict(steam_id="T1", team="T", alive=True, x=x, y=0))
        for t, x in [(0, 0), (4, 20), (8, 0)]
    ]
    rows += [
        row("event", "public_killfeed", 5, dict(type="kill", victim_id="CT2", killer_id="T2", x=9888)),
        row("player_state", "team_context_conditional", 8, dict(steam_id="CT1", team="CT", x=9999, y=0)),
        row("player_state", "team_context_conditional", 8, dict(steam_id="T2", team="T", alive=True, x=12, y=30)),
        row("sound_information_observation", "communication_conditional", 6,
            dict(observer_id="T2", kind="footstep", source_side="CT", source_position={"x": 7777},
                 emitter_location={"status": "unavailable"}, region={"candidates": [{"label": "Mid"}]})),
        row("active_effects", "own_utility_tracking", 8, dict(thrower_id="T1", projectile_id="g", type="smoke", x=20, y=12)),
        row("round_context", "public_or_objective_proxy", 8, dict(phase="live", winner="FUTURE", end_tick=123456)),
    ]
    return dict(purpose="judgment", cut_tick=8, target_label="T1", side="T", round=1, tick_rate=64,
                participants=[{"team": s, "label": f"{s}{i}"} for s in ("T", "CT") for i in (1, 2)],
                map_reference={"pos_x": -3230, "pos_y": 1713, "scale": 5}, target_life={"can_act": True},
                alive_counts={"status": "derived_from_attested_complete_public_death_ledger", "counts": {"T": 2, "CT": 1}},
                records=rows)


def test_movement_and_admitted_channels_in_outgoing_request():
    facts, bindings = tempo_context(packet())
    assert facts["vivos_publicos"] == {"T": 2, "CT": 1}
    assert facts["movimiento"]["recorrido_xy_muestreado"] == 40
    assert facts["movimiento"]["desplazamiento_xy"] == 0
    score, movement = facts["marcador_publico"], facts["movimiento"]
    assert score["vivos"] == facts["vivos_publicos"]
    assert score["ref"] != movement["ref"]
    assert (score["acceso"], movement["acceso"]) == ("public_killfeed", "self_state")
    assert all(v["obs"] == v["disp"] == facts["tick"] for v in (score, movement))
    assert bindings["fuentes"][score["ref"]] == "#/base_vivos_publicos"
    assert bindings["base_vivos_publicos"]["bajas"] == [facts["bajas_publicas"][0]["ref"]]
    assert bindings["fuentes"][movement["ref"]] == "#/muestras_del_recorrido"
    assert bindings["muestras_del_recorrido"] == ["E1", "E2", "E3"]
    assert facts["C4"] is None and set(facts["aliados"]) == {"T2"}
    sound = next(s for s in facts["senales"] if s["clase"] == "sound_information_observation")
    assert (sound["acceso"], sound["observador"], sound["regiones_posibles"]) == ("communication_conditional", "T2", ["Mid"])
    assert any(s["acceso"] == "own_utility_tracking" and s["xy"] == [20, 12] for s in facts["senales"])
    text = reading_request(facts)["input"][1]["content"]
    assert all(secret not in text for secret in ("9888", "9999", "7777", "FUTURE", "123456"))
    assert "p_player_state" not in text and "#/" not in text


def test_incomplete_killfeed_and_single_sample_cannot_support_aggregate_citations():
    p = packet()
    p["alive_counts"] = {"status":"unknown_without_complete_public_death_ledger", "counts":None}
    p["records"] = p["records"][2:]
    facts, local = tempo_context(p)
    assert facts["vivos_publicos"] is None and facts["marcador_publico"] is None
    assert "base_vivos_publicos" not in local
    assert facts["movimiento"]["muestras"] == 1 and "ref" not in facts["movimiento"]
    assert local["muestras_del_recorrido"] == [facts["estado_propio"]["ref"]]
    assert all(not source.startswith("#/") for source in local["fuentes"].values())


def test_equal_ticks_and_zero_deaths():
    p = packet()
    p["records"] = [r for r in p["records"] if r["access"] != "public_killfeed"]
    p["alive_counts"]["counts"] = {"T": 2, "CT": 2}
    duplicate = deepcopy(p["records"][1])
    p["records"].append(duplicate)
    facts, local = tempo_context(p)
    assert facts["marcador_publico"]["vivos"] == {"T": 2, "CT": 2}
    assert local["base_vivos_publicos"] == {"plantilla":{"T1":"T","T2":"T","CT1":"CT","CT2":"CT"}, "bajas":[]}
    assert facts["movimiento"]["muestras"] == 3
    duplicate["record"]["x"] += 5
    with pytest.raises(ValueError, match="conflicting own positions"):
        tempo_context(p)


@pytest.mark.parametrize("change", [
    {"recipient_id": "T2"}, {"availability_tick": 9}, {"observation_tick": 9},
    {"access": "spectator"}, {"condition": None},
])
def test_reject_bad_source_or_timing(change):
    p = packet()
    p["records"][-3].update(change)
    with pytest.raises(ValueError):
        tempo_context(p)


def test_conditional_and_direct_contacts_remain_separate_and_causal():
    p = packet()
    signal = deepcopy(p["records"][-3])
    signal.update(access="individual_proxy", observation_tick=7, availability_tick=8)
    signal["record"].update(observer_id="T1", emitter_location={
        "status": "located", "contact_id": "audible-contact:1", "position": {"x": 42, "y": 51}})
    p["records"].append(signal)
    f, _ = tempo_context(p)
    sound = next(s for s in f["senales"] if s.get("contact_id") == "audible-contact:1")
    assert (sound["obs"], sound["disp"], sound["xy"]) == (7, 8, [42, 51])
    assert len([s for s in f["senales"] if s["clase"] == "sound_information_observation"]) == 2
    p["purpose"] = "discovery"
    with pytest.raises(ValueError):
        tempo_context(p)


def test_hidden_defuse_cannot_reach_attacker():
    p = packet()
    p["records"].append(row("bomb", "public_or_objective_proxy", 8,
                            dict(state="defusing", defuser_id="CT1", position_status="observed", x=7, y=12)))
    with pytest.raises(ValueError, match="hidden defending"):
        tempo_context(p)


def test_ambiguous_ally_position_keeps_both_map_volumes():
    p = packet()
    ally = next(r["record"] for r in p["records"] if r["record"].get("steam_id") == "T2")
    ally.update(z=0, place={"zone":None,"candidates":[{"label":"Underpass"},{"label":"BackAlley"}]})
    facts, _ = tempo_context(p)
    assert facts["aliados"]["T2"]["zonas_posibles"] == ["BackAlley","Underpass"]
    assert "zona" not in facts["aliados"]["T2"]


def test_clock_after_public_plant_is_an_estimate():
    p = packet()
    p["records"] += [row("event","public_or_objective_proxy",5,{"type":"bomb_plant"}),
                     row("clock_display","public_clock",8,{"time_remaining":35.390625})]
    clock = tempo_context(p)[0]["reloj"]
    assert clock["segundos"] == 35 and "estimación tras plantado" in clock["tipo"]


def test_ranking_requires_real_exposure_and_keeps_requests_separate(tmp_path):
    cut = tmp_path/"R01-8"
    cut.mkdir()
    facts, _ = tempo_context(packet())
    wire = json.dumps(reading_request(facts)).encode()
    pin = sha256(wire).hexdigest()
    (cut/"request.json").write_bytes(wire)
    (tmp_path/"receipt.json").write_text(json.dumps({"cuts":[{"round":1,"tick":8,"request_sha256":pin}]}))
    reading = {"prioridad_personal":"rutina","conducta_y_valor":"lectura de prueba",
               "alternativa_viable":"esperar","incertidumbre":"comunicación posible",
               "evidencias":[facts["aliados"]["T2"]["ref"]],"dependencias_condicionales":[]}
    def persist():
        response = {"status":"completed","model":"gpt-6-luna","service_tier":"default",
                    "output":[{"type":"message","content":[{"type":"output_text","text":json.dumps(reading)}]}]}
        (tmp_path/"R01-8.json").write_text(json.dumps({"request_sha256":pin,"response":response}))
    persist()
    with pytest.raises(ValueError, match="unexposed or undeclared"):
        ranking_request(tmp_path,tmp_path)
    reading["dependencias_condicionales"] = reading["evidencias"]
    persist()
    ranked = json.loads(ranking_request(tmp_path,tmp_path)["input"][1]["content"])
    assert set(ranked) == {"R01-8"} and "estado_propio" not in ranked["R01-8"]
    for key in ("evidencias", "dependencias_condicionales"):
        previous = reading[key]
        reading[key] = [f"Se necesitaría comunicación ({previous[0]})"]
        persist()
        with pytest.raises(ValueError, match="schema rejected"):
            ranking_request(tmp_path, tmp_path)
        reading[key] = previous
    reading["evidencias"] = [facts["movimiento"]["ref"], facts["marcador_publico"]["ref"]]
    reading["dependencias_condicionales"] = []
    persist()
    assert ranking_request(tmp_path, tmp_path)["model"] == "gpt-6-luna"
    # The middle own sample is a local ingredient, never displayed as an individual source.
    assert "E2" not in dict(_references(facts))
    reading["evidencias"] = ["E2"]
    persist()
    with pytest.raises(ValueError, match="unexposed or undeclared"):
        ranking_request(tmp_path, tmp_path)
    reading["evidencias"] = ["E999999"]
    persist()
    with pytest.raises(ValueError, match="unexposed or undeclared"):
        ranking_request(tmp_path,tmp_path)
