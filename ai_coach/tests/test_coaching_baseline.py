"""Synthetic controls for entry support screening and citation validity."""

from copy import deepcopy

import pytest

from ai_coach.coaching.contracts import validate_judgment, validate_summary
from ai_coach.coaching.survey import build_survey
from ai_coach.interpretation.replay_player_evidence import build_player_evidence
from ai_coach.interpretation.replay_player_match import archive_round
from ai_coach.interpretation.replay_player_transport import digest
from ai_coach.tests.test_coaching_flow import real_archive
from ai_coach.tests.test_replay_player_evidence import ROSTER, source


_TOGETHER = (0, 100, 200, 300)
_DELAYED = (0, 0, 100, 300)
_CANAL = ("Canal",) * 4


def _survey_path(positions, *, leader_positions=_TOGETHER, areas=None, leader_areas=None):
    data = source()
    ticks = (1300, 1364, 1428, 1492)
    frames = []
    for tick, leader_x, player_x in zip(ticks, leader_positions, positions, strict=True):
        frame = deepcopy(data["frame"])
        frame["tick"] = tick
        for item in [*frame["players"], frame["bomb"], *frame["projectiles"]]:
            item.update(observation_tick=tick, availability_tick=tick)
        players = {player["steam_id"]: player for player in frame["players"]}
        players["1"].update(x=leader_x, y=0, z=0)
        players["9"].update(x=player_x, y=0, z=0)
        for actor, zones in (("9", areas), ("1", leader_areas)):
            if zones is not None:
                players[actor]["last_nav_area"] = {
                    "name": zones[len(frames)], "source": "canonical.player_states",
                    "observation_tick": tick, "availability_tick": tick,
                }
        frames.append(frame)
    data.update(round=13, tick=ticks[-1], availability_tick=ticks[-1],
                frame=deepcopy(frames[-1]), frames=frames)
    context = build_player_evidence(
        data, ROSTER, target_player_id="9", source_alias="coach-fixture",
        purpose="discovery", tick_rate=64, public_deaths_complete=True,
    )
    descriptor = {
        "round": 13, "start_tick": ticks[0], "end_tick": ticks[-1],
        "side": "T", "roster": ROSTER, "target_label": "T3",
    }
    archive = archive_round(context, descriptor, target_id="9", source_sha256=digest(data))
    records = archive["context"]["model_input"]["records"]
    assert [(r["observation_tick"], r["record"]["x"]) for r in records
            if r["access"] == "self_state"] == list(zip(ticks, positions, strict=True))
    assert [(r["observation_tick"], r["record"]["x"]) for r in records
            if r["kind"] == "player_state" and r["access"] == "team_context_conditional"
            and r["record"]["steam_id"] == "T1"] == list(zip(ticks, leader_positions, strict=True))
    return build_survey(archive)["units"]


def _selected_states(units, actor):
    return {
        row["observation_tick"]: row["record"]
        for unit in units for row in unit["records"]
        if row["kind"] == "player_state" and row["record"]["steam_id"] == actor
    }


def test_baseline_survey_distinguishes_intermediate_separation_without_area():
    together = _survey_path(_TOGETHER)
    separated = _survey_path(_DELAYED)
    different_end = _survey_path([0, 0, 100, 200])
    assert separated != different_end
    assert together != separated


@pytest.mark.parametrize("slower", ["T3", "T1"])
def test_baseline_survey_preserves_same_area_pace_change_for_either_player(slower):
    units = _survey_path(
        _DELAYED if slower == "T3" else _TOGETHER,
        leader_positions=_DELAYED if slower == "T1" else _TOGETHER,
        areas=_CANAL, leader_areas=_CANAL,
    )
    behind = _selected_states(units, slower)
    ahead = _selected_states(units, "T1" if slower == "T3" else "T3")
    assert any(behind[tick]["x"] < ahead[tick]["x"] for tick in behind.keys() & ahead.keys())


@pytest.mark.parametrize("crossing", ["T3", "T1"])
def test_baseline_survey_keeps_first_dated_area_change_and_matching_snapshot(crossing):
    entering = ("Canal", "Canal", "BombsiteA", "BombsiteA")
    units = _survey_path(
        _TOGETHER,
        areas=entering if crossing == "T3" else _CANAL,
        leader_areas=entering if crossing == "T1" else _CANAL,
    )
    for actor in ("T3", "T1"):
        states = _selected_states(units, actor)
        assert 1428 in states
        assert states[1428]["last_nav_area"] == {
            "name": "BombsiteA" if crossing == actor else "Canal",
            "source": "canonical.player_states",
            "observation_tick": 1428, "availability_tick": 1428,
        }


def test_baseline_citation_validity_does_not_establish_health_claim():
    """Block 1.5 must block both contradictions before publication."""
    archive = real_archive(13, purpose="judgment", cut_offset=0)
    records = archive["context"]["model_input"]["records"]
    row = next(r for r in records if r["kind"] == "player_state" and r["access"] == "self_state")
    assert row["record"]["alive"] is True
    assert row["record"]["health"] == 100
    aliases = archive["wire_bindings"]["evidence_aliases"]
    eid = next(alias for alias, native in aliases.items() if native == row["evidence_id"])
    claim = {"evidence_ids": [eid], "dependencies": []}
    judgment = {
        "schema_id": "stratai.coach_judgment@1", "case_id": "J01",
        "round": 13, "cut_tick": 1300, "assessment": "change",
        "interpretation": {**claim, "text": "T3 tiene 1 de vida.",
                           "uncertainty": ["Voz desconocida."]},
        "recommendations": [{
            **claim, "actor_label": "T3", "at_tick": 1300, "action": "Espera.",
            "rationale": "Solo tienes 1 de vida.", "alternatives": [],
        }],
        "limits": ["Ensayo."],
    }
    summary = {
        "schema_id": "stratai.coach_summary@1", "summary": "T3 ya estaba muerto.",
        "priorities": [{"case_ids": ["J01"], "reason": "T3 ya estaba muerto.",
                        "teaching": "No esperes."}],
        "limits": ["Ensayo."],
    }
    rounds = {13: archive}
    with pytest.raises(ValueError, match="citation original was not exposed"):
        validate_judgment(judgment, archive, "J01", rounds.__getitem__, {})
    exposure = {(13, eid): archive["archive_sha256"]}
    proof = validate_judgment(judgment, archive, "J01", rounds.__getitem__, exposure)
    assert [entry["record"] for entry in proof["resolved_evidence"]] == [row["record"]] * 2
    assert proof["valid"] is True
    assert proof["tactical_quality_approved"] is False

    selection = validate_summary(summary, [{"case_id": "J01", "reading": judgment}])
    assert selection["selected_case_ids"] == ["J01"]
    assert selection["valid"] is True
    assert selection["tactical_quality_approved"] is False
