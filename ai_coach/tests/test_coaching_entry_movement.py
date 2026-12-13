"""Opt-in Mirage review uses the same validated individual archives as the crossing control."""
from copy import deepcopy
from dataclasses import replace

import pytest

from ai_coach.coaching.entry_movement import MIRAGE_REFERENCE, detect_advances
from ai_coach.coaching.entry_review import EntryPremises, ReviewedOption, review_round
from ai_coach.coaching.entry_support import Assessment, review_advances
from ai_coach.interpretation.replay_player_evidence import build_player_evidence
from ai_coach.interpretation.replay_player_match import archive_round, restore_player_projection
from ai_coach.tests.test_coaching_entry_review import archive


def movement(*, cut=None, end=1320, edit=None, reference=MIRAGE_REFERENCE, rate=64):
    base = archive()
    view = restore_player_projection(base["context"])
    tail = end if cut is None else cut
    frames = []
    for offset in range(0, tail - 1300 + 1, 4):
        tick = 1300 + offset
        date = dict(observation_tick=tick, availability_tick=tick)
        frame = deepcopy(view["frames"][0])
        frame.update(tick=tick, projectiles=[], round_context=dict(**date, phase="preplant", pause_state="running"))
        frame["bomb"].update(date)
        for p in frame["players"]:
            actor = p["steam_id"]
            p.update(**date, x=100 - offset, y=40, z=0)
            p["last_nav_area"].update(**date, name="TSpawn" if actor == "7" else "TRamp")
        frames.append(frame)
    view.update(place_reference_id=reference, tick=tail, availability_tick=tail, frames=frames)
    if edit:
        edit(view)
    view["frame"] = deepcopy(frames[-1])
    context = build_player_evidence(view, base["descriptor"]["roster"], target_player_id="9",
        source_alias=base["source_alias"], purpose="discovery" if cut is None else "judgment",
        tick_rate=rate, public_deaths_complete=True)
    return archive_round(context, dict(base["descriptor"], end_tick=end), target_id="9", source_sha256="c"*64)


def player(frame, actor="1"):
    return next(p for p in frame["players"] if p["steam_id"] == actor)


def run(data, signal, claim, fresh, status="fulfilled"):
    item = Assessment(signal, claim.tick, "review", status, "private", action="private", alternative="private")
    return review_round(data, [item], {signal.group_id: claim}, lambda *_: fresh, by_advance=True)


def premises(tick=1312, **changes):
    return replace(EntryPremises("T3", "T1", tick, True, 100, "carried", "T1", "TRamp", "TRamp", "supported"), **changes)


def test_detection_before_crossing_is_opt_in_and_never_automatically_judged():
    data = movement()
    assert not review_round(data, [], {}, None)["cards"]
    pending = review_round(data, [], {}, None, by_advance=True)
    card, = pending["cards"]
    assert card["status"] == "pending" and card["tick"] == 1308 and card["scope"] == "discovery"
    assert not pending["summary"]["scored"] and not pending["player"]
    signal, = detect_advances(data)
    assert signal.inside_tick is None and signal.end_reason == "cut"
    assert [r.available for r in signal.trace] == [1300, 1304, 1308]
    assert all(r.condition for r in signal.trace)
    assert not signal.includes(1307) and signal.includes(1308)
    result = run(data, signal, premises(), movement(cut=1312))
    assert result["summary"]["measurement"] == "1 de 1" and not result["player"]
    row, = result["cards"]
    assert row["scope"] == "judgment" and "private" not in str(row)
    assert {r["available"] for r in row["citations"]} == {1300, 1304, 1308, 1312}


@pytest.mark.parametrize("kwargs", [dict(cut=1308), dict(rate=32), dict(reference="f"*64)])
def test_wrong_archive_purpose_rate_or_map(kwargs):
    data = movement(**kwargs)
    with pytest.raises(ValueError):
        detect_advances(data)


def test_same_site_one_choice_and_selected_actor_survives_change_of_route():
    def together(view):
        for frame in view["frames"]:
            name = "PalaceInterior" if frame["tick"] <= 1308 else "Scaffolding"
            player(frame, "7")["last_nav_area"]["name"] = name

    data = movement(edit=together)
    lead, second = detect_advances(data)
    assert lead.group_id == second.group_id and second.routes == ((1308, "palacio"), (1312, "salida A"))
    claim = premises(ally="T2", ally_area="Scaffolding")
    result = run(data, second, claim, movement(edit=together, cut=1312))
    row, = result["cards"]
    assert row["ally"] == "T2" and result["summary"]["scored"] == 1
    assert row["id"] == lead.group_id and "palacio" in str(row["evidence"])
    with pytest.raises(ValueError, match="multiple judgments"):
        review_advances([lead, second], [Assessment(s, 1312, "review", "fulfilled", "ok", action="ok")
                                        for s in (lead, second)])


def test_incompatible_choice_or_unverified_alternative_is_silent():
    data = movement()
    signal, = detect_advances(data)
    active = movement(cut=1312)
    option = ReviewedOption("review", active["archive_sha256"], "T3", "T1", 1312, "accompany", True, "better")
    for bad in [None, replace(option, feasible=False), replace(option, comparison="equal"),
                replace(option, reviewer="other"), replace(option, archive_ref=data["archive_sha256"])]:
        result = run(data, signal, premises(choice="missed", option=bad), active, "failed")
        assert result["cards"][0]["status"] == "insufficient"
        assert not result["player"] and not result["summary"]["scored"]
    verified = run(data, signal, premises(choice="missed", option=option), active, "failed")
    assert verified["summary"]["counts"]["failed"] == 1
    assert verified["player"] == [dict(id=signal.group_id, tick=1312, action="Acompañar la entrada del compañero.")]
    equal = run(data, signal, premises(choice="covered", option=replace(option, comparison="equal")),
                active, "valid_alternative")
    assert equal["summary"]["counts"]["valid_alternative"] == 1
    assert not equal["summary"]["scored"] and not equal["player"]


def test_cut_must_confirm_movement_and_not_depend_on_future_frames():
    def other_route(view):
        player(view["frames"][1])["x"] = 91

    def future(view):
        player(view["frames"][-1])["last_nav_area"]["name"] = "BombsiteA"

    def disconnected(view):
        player(view["frames"][-1], "9")["last_nav_area"]["name"] = "Apartments"

    fresh = movement(cut=1312)
    baseline = []
    for data in (movement(), movement(edit=future)):
        signal, = detect_advances(data)
        row, = run(data, signal, premises(), fresh)["cards"]
        assert row["status"] == "fulfilled"
        row.pop("id")  # Discovery hash changes with the future by construction.
        baseline.append(row)
        for edit, area in [(other_route, "TRamp"), (disconnected, "Apartments")]:
            result = run(data, signal, premises(own_area=area), movement(cut=1312, edit=edit))
            assert result["cards"][0]["status"] == "insufficient" and not result["summary"]["scored"]
    assert baseline[0] == baseline[1]


def test_short_pause_retreat_and_reopening_leave_a_real_gap():
    def back(view):
        for frame, x in zip(view["frames"], [100, 95, 90, 93, 93, 102, 97, 92]):
            player(frame)["x"] = x

    data = movement(end=1328, edit=back)
    first, again = detect_advances(data)
    assert first.before_tick == 1320 and first.end_reason == "retreated"
    assert first.group_id == again.group_id and again.approach.available == 1328
    for s, t in [(first, 1307), (first, 1320), (again, 1324)]:
        with pytest.raises(ValueError, match="outside active"):
            review_advances([first, again], [Assessment(s, t, "review", "excluded", "no opportunity")])
    result = run(data, first, premises(choice="no_opportunity"), movement(cut=1312, end=1328, edit=back), "excluded")
    assert result["summary"]["counts"]["excluded"] == 1 and not result["summary"]["scored"]


def test_different_access_and_axis_have_separate_retreat_rules():
    def stairs(view):
        for i, frame in enumerate(view["frames"]):
            p = player(frame)
            p["last_nav_area"]["name"] = "PalaceInterior" if i < 3 else "Scaffolding"
            if i >= 3:
                p["x"] = 80 + i * 10

    def corner(view):
        for i, frame in enumerate(view["frames"]):
            p = player(frame)
            p["last_nav_area"]["name"] = "Apartments" if i < 3 else "position.alleyac"
            p.update(x=110 + i, y=100 - 4*i)
    signal, = detect_advances(movement(edit=stairs))
    assert signal.end_reason == "cut" and len(signal.routes) == 2
    signal, = detect_advances(movement(edit=corner))
    assert signal.before_tick == 1320 and signal.end_reason == "retreated"


def test_an_interruption_or_end_of_round_cannot_bridge_two_trajectories():
    def gap(view):
        view["frames"].pop(3)

    def paused(view):
        view["frames"][3]["round_context"]["pause_state"] = "paused"

    def ended(view):
        view["frames"][3]["round_context"]["phase"] = "ended"

    def missing(view):
        player(view["frames"][3]).pop("x")

    for edit in (gap, paused, ended, missing):
        signal, = detect_advances(movement(edit=edit))
        assert signal.before_tick == 1312 and not signal.includes(1312)


def test_volume_crossing_does_not_replace_navigation_or_extend_a_death():
    def cross(view):
        for frame in view["frames"]:
            tick = frame["tick"]
            player(frame)["place"] = dict(observation_tick=tick, availability_tick=tick, status="mapped",
                reference_id=MIRAGE_REFERENCE, zone="TRamp" if tick < 1312 else "BombsiteA")
            if tick > 1314:
                player(frame).update(alive=False, health=0, has_c4=False)
                frame["bomb"].update(state="dropped", carrier_id=None)
        if view["tick"] >= 1314:
            view["deaths"].append(dict(tick=1314, availability_tick=1314, victim_id="1", team="T",
                                       knowledge="simulated_team_communication"))

    data = movement(edit=cross)
    signal, = detect_advances(data)
    assert signal.inside_tick == 1312 and signal.before_tick == 1314 and signal.end_reason == "ally_down"
    assert signal.volumes[-1] == "TRamp" and signal.approach.area == "TRamp"
    assert run(data, signal, premises(), movement(cut=1312, edit=cross))["summary"]["scored"] == 1
    with pytest.raises(ValueError, match="outside active"):
        run(data, signal, premises(1314), None)
