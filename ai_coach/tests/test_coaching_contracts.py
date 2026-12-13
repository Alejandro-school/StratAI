"""Contracts for the maintained coach, without historical runtime imports."""

import pytest

from ai_coach.coaching import contracts


def test_discovery_uses_the_actual_round_numbers_and_keeps_zero_valid():
    numbers = (2, 9, 25)
    value = {
        "round_reviews": [
            {
                "round": n,
                "coverage": "Index only.",
                "status": "insufficient",
                "evidence_ids": [],
            }
            for n in numbers
        ],
        "candidates": [],
        "limits": ["No originals read."],
    }
    proof = contracts.validate_discovery(
        value, lambda n: pytest.fail("no originals"), {}, round_numbers=numbers
    )
    assert proof["rounds_index_only"] == list(numbers)
    assert proof["analysis_status"] == "insufficient_review"
    assert proof["exhaustive_review_verified"] is False


def test_prompt_describes_only_available_capabilities():
    payload = {"participant_ref": "M2", "source_alias": "synthetic", "round": 25}
    body = contracts.request(
        "judgment", payload, contracts.obj({}), tools_enabled=False
    )
    text = body["input"][0]["content"]
    assert body["tools"] == [] and body["tool_choice"] == "none"
    assert "read_match_evidence_batch" not in text
    assert "M7" not in text and "C004" not in text
    assert "review_question" in text


def test_strict_json_rejects_ambiguous_or_nonfinite_input():
    for text in ('{"a":1,"a":2}', '{"a":NaN}'):
        with pytest.raises(ValueError):
            contracts.strict_json(text)


def test_discovery_tool_can_only_request_declared_rounds():
    body = contracts.request(
        "discovery", {"round_count": 3}, contracts.discovery_schema((2, 9, 25))
    )
    schema = body["tools"][0]["parameters"]["properties"]["queries"]["items"][
        "properties"
    ]["round_number"]
    contracts.check(25, schema)
    with pytest.raises(ValueError):
        contracts.check(3, schema)


@pytest.mark.parametrize(
    "usage", [None, [], {"input_tokens_details": None}, {"output_tokens_details": []}]
)
def test_malformed_usage_has_no_admitted_charge(usage):
    with pytest.raises(ValueError):
        contracts.usage_cost(usage, 100)


from copy import deepcopy
from functools import partial

contract = contracts
validate_discovery = partial(contracts.validate_discovery, round_numbers=range(1, 21))


def reading():
    return {
        "round_reviews": [
            {
                "round": n,
                "coverage": "Only partial index.",
                "status": "insufficient",
                "evidence_ids": [],
            }
            for n in range(1, 21)
        ],
        "candidates": [],
        "limits": ["No claim of absence of errors."],
    }


def archive():
    rows = [
        {
            "evidence_id": f"p{i}",
            "availability_tick": tick,
            "observation_tick": tick,
            "kind": "shots",
            "access": "self_action",
        }
        for i, tick in enumerate((109888, 109920, 109952), 1)
    ]
    return {
        "archive_sha256": "h18",
        "round": 18,
        "cut_tick": 110000,
        "context": {"model_input": {"records": rows}},
        "wire_bindings": {"evidence_aliases": {f"E{i}": f"p{i}" for i in range(1, 4)}},
    }


@pytest.fixture
def source(monkeypatch):
    value = archive()
    monkeypatch.setattr(contract, "check_archive", lambda a: a)

    def resolve(ctx, ids):
        return [
            {
                "cut_tick": next(
                    r["availability_tick"]
                    for r in ctx["model_input"]["records"]
                    if r["evidence_id"] == eid
                )
            }
            for eid in ids
        ]

    monkeypatch.setattr(contract, "resolve_player_candidates", resolve)
    return value, lambda n: value, {(18, f"E{i}"): "h18" for i in range(1, 4)}


def candidate(value, *, anchor="E3", start="E1", end="E3", mode="continuation"):
    value["round_reviews"][17].update(status="candidate", evidence_ids=["E1", "E3"])
    value["candidates"] = [
        {
            "round": 18,
            "anchor_evidence_id": anchor,
            "review_start_evidence_id": start,
            "review_end_evidence_id": end,
            "review_mode": mode,
            "support_evidence_ids": list(dict.fromkeys([start, end])),
            "why_review": "Review duration without assuming an error.",
        }
    ]
    return value


def test_index_only_is_insufficient_and_not_twenty_rounds_reviewed():
    proof = validate_discovery(reading(), lambda n: pytest.fail("no originals"), {})
    assert proof["rounds_with_originals"] == 0
    assert proof["rounds_index_only"] == list(range(1, 21))
    assert proof["analysis_status"] == "insufficient_review"
    assert proof["exhaustive_review_verified"] is False
    assert "rounds_index_reviewed" not in proof


def test_cannot_call_index_only_not_selected():
    value = reading()
    value["round_reviews"][0]["status"] = "not_selected"
    with pytest.raises(ValueError):
        validate_discovery(value, lambda n: pytest.fail("no originals"), {})


def test_later_burst_support_cannot_judge_first_shot(source):
    _, load, exposure = source
    with pytest.raises(ValueError, match="after decision cut"):
        validate_discovery(candidate(reading(), anchor="E1"), load, exposure)


def test_continuation_at_later_cut_has_only_neutral_temporal_metadata(source):
    _, load, exposure = source
    proof = validate_discovery(candidate(reading()), load, exposure)
    anchor = proof["anchors"][0]
    assert anchor["cut_tick"] == 109952
    assert anchor["review_scope"] == {
        "mode": "continuation",
        "start_tick": 109888,
        "end_tick": 109952,
    }
    assert "why_review" not in str(anchor)
    assert proof["rounds_with_originals"] == 1
    assert proof["coverage"][17]["confirmed_originals"] == 3


def test_first_shot_can_be_reviewed_as_instant_action(source):
    _, load, exposure = source
    value = candidate(reading(), anchor="E1", end="E1", mode="instant")
    proof = validate_discovery(value, load, exposure)
    assert proof["anchors"][0]["cut_tick"] == 109888


def test_continuation_requires_nonempty_interval(source):
    _, load, exposure = source
    with pytest.raises(ValueError, match="continuation"):
        validate_discovery(candidate(reading(), anchor="E1", end="E1"), load, exposure)


@pytest.mark.parametrize(
    "mutation",
    ["unexposed", "foreign_archive", "support_after_cut", "reverse_interval"],
)
def test_temporal_support_requires_received_originals(source, mutation):
    _, load, exposure = source
    value = candidate(reading())
    if mutation == "unexposed":
        exposure.pop((18, "E3"))
    elif mutation == "foreign_archive":
        exposure[(18, "E3")] = "other"
    elif mutation == "support_after_cut":
        value["candidates"][0].update(
            anchor_evidence_id="E2",
            review_end_evidence_id="E2",
            support_evidence_ids=["E1", "E2", "E3"],
        )
    else:
        value["candidates"][0].update(
            review_start_evidence_id="E3", review_end_evidence_id="E1"
        )
    with pytest.raises(ValueError):
        validate_discovery(value, load, exposure)


def test_twenty_expanded_rounds_still_do_not_prove_exhaustive_review(source):
    item, _, _ = source
    value = reading()
    exposure = {(n, "E1"): "h18" for n in range(1, 21)}
    for row in value["round_reviews"]:
        row.update(status="not_selected", evidence_ids=["E1"])

    def load(number):
        result = deepcopy(item)
        result["round"] = number
        return result

    proof = validate_discovery(value, load, exposure)
    assert proof["rounds_with_originals"] == 20 and proof["rounds_index_only"] == []
    assert proof["analysis_status"] == "partial_review"
    assert proof["exhaustive_review_verified"] is False
