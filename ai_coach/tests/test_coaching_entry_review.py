"""Internal entry cards are gated before any scoring or candidate text."""
from copy import deepcopy
from dataclasses import replace

import pytest

from ai_coach.coaching.entry_review import EntryPremises, ReviewedOption, check_premises, review_round
from ai_coach.coaching.entry_support import Assessment, detect_entries
from ai_coach.interpretation.replay_player_evidence import build_player_evidence
from ai_coach.interpretation.replay_player_match import archive_round, restore_player_projection
from ai_coach.tests.test_coaching_flow import real_archive


def archive(purpose="discovery", offset=3, *, planted=False, health=100, source="c", extra_carrier=False, both=False, ally_health=100):
    base = real_archive(13, purpose=purpose, cut_offset=offset)
    view = restore_player_projection(base["context"])
    for frame in view["frames"]:
        tick = frame["tick"]
        for p in frame["players"]:
            actor = p["steam_id"]
            p["last_nav_area"] = dict(observation_tick=tick, availability_tick=tick,
                name="BombsiteA" if actor == "1" and tick >= 1302 else "Lane", source="canonical.player_states")
            if planted and tick == 1300:
                p["last_nav_area"]["name"] = "Spawn"
            p["has_c4"] = actor == "1" and not planted
            if actor == "7" and extra_carrier:
                p["has_c4"] = True
            if actor == "7" and both and tick >= 1302:
                p["last_nav_area"]["name"] = "BombsiteB"
            if actor == "1":
                p["health"] = ally_health
            if actor == "9":
                p["health"] = 100 if tick == 1300 else health
        frame["bomb"].update(state="planted" if planted else "carried", carrier_id=None if planted else "1")
    view["frame"] = deepcopy(view["frames"][-1])
    context = build_player_evidence(view, base["descriptor"]["roster"], target_player_id="9",
        source_alias=base["source_alias"], purpose=purpose, public_deaths_complete=True)
    return archive_round(context, base["descriptor"], target_id="9", source_sha256=source*64)


@pytest.fixture()
def example():
    discovery = archive()
    signal, = detect_entries(discovery).signals
    active = archive("judgment", 1)
    item = Assessment(signal, 1301, "reviewer", "fulfilled", "T3 ya estaba muerto.", action="1 de vida.")
    claim = EntryPremises("T3", "T1", 1301, True, 100, "carried", "T1", "Lane", "Lane", "supported")
    return discovery, item, active, claim


def evaluate(example, *, assessment=None, claim=None, cut=None):
    discovery, item, active, original = example
    return review_round(discovery, [assessment or item], {item.signal.id: claim or original},
                        lambda number, tick: cut or active)


def test_human_success_is_counted_but_untrusted_prose_and_future_never_reach_player(example):
    result = evaluate(example)
    assert result["summary"]["measurement"] == "1 de 1"
    assert result["cards"][0]["publication"] == "silent" and result["player"] == []
    assert "muerto" not in str(result) and "1 de vida" not in str(result)
    card, = result["cards"]
    assert card["target"] == "T3" and card["ally"] == "T1" and card["tick"] == 1301
    assert card["cut_archive"] == example[2]["archive_sha256"]
    assert card["cut_archive"] != example[0]["archive_sha256"]
    assert len(card["citations"]) >= 3 and all(c["available"] <= 1301 for c in card["citations"])
    assert any(c["condition"] for c in card["citations"])
    assert "BombsiteA" not in str(card["evidence"])


@pytest.mark.parametrize("patch", [
    {"actor": "T2"}, {"ally": "T2"}, {"tick": 1302}, {"alive": False}, {"alive": 1},
    {"health": 1}, {"health": True}, {"carrier": "T3"}, {"bomb_state": "planted"},
    {"own_area": "BombsiteB"}, {"ally_area": "BombsiteA"}, {"choice": "missed"}, {"choice": []}, {"carrier": []},
])
def test_bad_premise_stays_internally_visible_and_unscored(example, patch):
    result = evaluate(example, claim=replace(example[3], **patch))
    card, = result["cards"]
    assert card["status"] == "insufficient" and card["publication"] == "silent"
    assert card["reason"] and result["summary"]["measurement"] == "sin medición"
    assert result["player"] == [] and not result["summary"]["highlights"]


def test_cut_must_be_fresh_current_same_round_and_source(example):
    for cut in (example[0], archive("judgment", 2), archive("judgment", 1, source="d"),
                archive("judgment", 1, health=72), real_archive(12, purpose="judgment", cut_offset=1)):
        assert evaluate(example, cut=cut)["cards"][0]["status"] == "insufficient"
    assert evaluate(example, cut=archive("judgment", 1, extra_carrier=True))["summary"]["scored"] == 0
    assert evaluate(example, cut=archive("judgment", 1, ally_health=150))["summary"]["scored"] == 0
    damaged = deepcopy(example[2])
    damaged["context"]["model_input"]["records"][0]["availability_tick"] = 1401
    assert evaluate(example, cut=damaged)["summary"]["scored"] == 0


def cut_between_frames(victim, carrier="1", *, channel="events", present=True):
    """The kill feed is current while the last team sample is one tick older."""
    base = archive("judgment", 1)
    view = restore_player_projection(base["context"])
    view["frames"].pop()
    frame = view["frames"][-1]
    frame["bomb"]["carrier_id"] = carrier
    for player in frame["players"]:
        player["has_c4"] = player["steam_id"] == carrier
    view["frame"] = deepcopy(frame)
    # The projector refreshes the current HUD but preserves the historical sample.
    current = next(p for p in view["frame"]["players"] if p["steam_id"] == victim)
    if present:
        current.update(alive=False, health=0, has_c4=False)
    else:
        view["frame"]["players"].remove(current)
    death = dict(id="public-death", victim_id=victim, tick=1301, availability_tick=1301)
    if channel == "events":
        view["events"].append(dict(death, type="kill", knowledge="public_killfeed", victim_team="T"))
    else:
        source = view["frame"] if channel == "death_markers" else view
        source.setdefault(channel, []).append(dict(death, team="T", knowledge="simulated_team_communication"))
    context = build_player_evidence(view, base["descriptor"]["roster"], target_player_id="9",
                                    source_alias=base["source_alias"], purpose="judgment", public_deaths_complete=True)
    return archive_round(context, base["descriptor"], target_id="9", source_sha256=base["source_sha256"])


@pytest.mark.parametrize("victim", ["1", "7"])
def test_public_death_overrides_stale_ally_or_carrier_snapshot(example, victim):
    claim = replace(example[3], carrier="T2")
    result = evaluate(example, claim=claim, cut=cut_between_frames(victim, "7"))
    card, = result["cards"]
    assert card["status"] == "insufficient" and card["publication"] == "silent"
    assert result["summary"]["scored"] == 0 and result["player"] == []


@pytest.mark.parametrize("channel", ["events", "deaths", "death_markers"])
@pytest.mark.parametrize("victim", ["1", "7"])
def test_missing_current_player_cannot_revive_from_history(example, channel, victim):
    active = cut_between_frames(victim, "7", channel=channel, present=False)
    with pytest.raises(ValueError, match="baja"):
        check_premises(active, replace(example[3], carrier="T2"))


def test_public_death_blocks_even_an_assisted_correction(example):
    _, item, _, claim = example
    active = cut_between_frames("1", "7")
    option = ReviewedOption(item.reviewer, active["archive_sha256"], claim.actor, claim.ally,
                            claim.tick, "accompany", True, "better")
    missed = replace(item, status="failed", alternative="accompany")
    result = evaluate(example, cut=active, assessment=missed,
                      claim=replace(claim, carrier="T2", choice="missed", option=option))
    assert result["summary"]["scored"] == 0 and not result["player"]
    assert result["cards"][0]["status"] == "insufficient"


def test_unrelated_public_death_does_not_invalidate_support(example):
    assert evaluate(example, cut=cut_between_frames("7"))["summary"]["measurement"] == "1 de 1"


def test_missing_cut_missing_premises_and_no_review_are_different(example):
    discovery, item, _, claim = example
    def unavailable(*_):
        raise TimeoutError("do not expose technical details")
    for assessments, facts, expected in (([], {}, "pending"), ([item], {}, "insufficient"),
                                        ([item], {item.signal.id: claim}, "pending")):
        result = review_round(discovery, assessments, facts, unavailable)
        assert result["cards"][0]["status"] == expected
        assert not result["player"] and "technical details" not in str(result)


def test_unsupported_correction_or_equal_alternative_never_becomes_a_personal_error(example):
    _, item, cut, claim = example
    miss = replace(item, status="failed", alternative="Invented recommendation")
    option = ReviewedOption("reviewer", cut["archive_sha256"], "T3", "T1", 1301, "accompany", True, "better")
    for invalid in [None, replace(option, feasible=False), replace(option, feasible=1),
                    replace(option, tick=1302), replace(option, reviewer=""), replace(option, reviewer="other"), replace(option, actor="T2"),
                    replace(option, archive_ref="other"), replace(option, comparison="equal"),
                    replace(option, action="unknown"), replace(option, ally="CT1")]:
        result = evaluate(example, assessment=miss, claim=replace(claim, choice="missed", option=invalid))
        assert not result["player"] and result["summary"]["scored"] == 0
    equal = evaluate(example, assessment=replace(miss, status="valid_alternative"),
                     claim=replace(claim, choice="covered", option=replace(option, comparison="equal")))
    assert equal["summary"]["counts"]["valid_alternative"] == 1
    assert not equal["player"] and not equal["summary"]["scored"]
    supported = evaluate(example, assessment=miss, claim=replace(claim, choice="missed", option=option))
    assert supported["summary"]["measurement"] == "0 de 1" and len(supported["player"]) == 1
    assert supported["cards"][0]["publication"] == "candidate"
    assert "Invented" not in str(supported) and "muerto" not in str(supported)


def test_after_plant_and_no_candidates_never_request_a_live_judgment():
    def forbidden(*_):
        pytest.fail("No decision")
    result = review_round(archive(planted=True), [], {}, forbidden)
    assert result["cards"][0]["status"] == "excluded"
    assert "plant" in result["cards"][0]["reason"]
    assert len(result["cards"][0]["citations"]) >= 2
    assert all(c["available"] <= result["cards"][0]["tick"] for c in result["cards"][0]["citations"])
    empty = review_round(real_archive(13), [], {}, forbidden)
    assert not empty["cards"] and not empty["player"]


def test_real_baseline_rejects_both_contradictions_despite_valid_self_citation():
    cut = real_archive(13, purpose="judgment", cut_offset=0)
    claim = EntryPremises("T3", "T1", 1300, True, 100, "dropped", None, None, None, "supported")
    for false in [replace(claim, health=1), replace(claim, alive=False)]:
        with pytest.raises(ValueError, match="vida"):
            check_premises(cut, false)


def test_same_decision_requires_a_link_to_the_verified_support(example):
    _, item, active, original = example
    discovery = archive(both=True)
    signals = {s.ally: s for s in detect_entries(discovery).signals}
    support = replace(item, signal=signals["T1"])
    duplicate = replace(item, signal=signals["T2"], status="excluded")
    claim = replace(original, choice="same_decision", ally="T2", support_id=support.signal.id)

    def verify(link, other):
        return review_round(discovery, [support, duplicate],
                            {support.signal.id: other, duplicate.signal.id: link},
                            lambda *_: active)["summary"]["counts"]

    assert verify(claim, original)["excluded"] == 1
    assert verify(claim, replace(original, health=55))["insufficient"] == 2
    for wrong in ("unrelated", duplicate.signal.id, None):
        assert verify(replace(claim, support_id=wrong), original)["insufficient"] == 1
