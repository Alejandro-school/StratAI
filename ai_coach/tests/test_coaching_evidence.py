"""Original-record retrieval regressions; no network or historical imports."""

from copy import deepcopy
import pytest
from ai_coach.coaching import evidence as data, contracts as contract


def archive(number=3, purpose="discovery", cut=120):
    rows = [
        {
            "evidence_id": f"p{i}",
            "kind": "event" if i == 2 else "player_state",
            "observation_tick": 100 + i,
            "availability_tick": 100 + i,
            "recipient_id": "T3",
            "access": "self_action" if i == 2 else "self_state",
            "condition": "",
            "record": {
                "type": "grenade_throw" if i == 2 else "state",
                "health": 100 - i,
                "source": {"reference": f"ref{i}"},
            },
        }
        for i in range(5)
    ]
    return {
        "archive_sha256": f"hash{number}",
        "source_alias": "different-case",
        "participant_ref": "M28",
        "round": number,
        "start_tick": 100,
        "end_tick": 120,
        "cut_tick": cut,
        "target_label": "T3",
        "person_bindings": {"T3": "M28"},
        "context": {
            "model_input": {
                "purpose": purpose,
                "tick_rate": 64,
                "side": "T",
                "map_reference": {},
                "source_policies": {},
                "records": rows,
            }
        },
        "wire_bindings": {
            "reference_aliases": {f"R{i}": f"ref{i}" for i in range(5)},
            "evidence_aliases": {f"E{i + 1}": f"p{i}" for i in range(5)},
        },
    }


def query(**extra):
    return {
        "round_number": 3,
        "mode": "directory",
        "evidence_ids": [],
        "kinds": [],
        "accesses": [],
        "from_tick": None,
        "before_tick": None,
        "cursor": None,
        "limit": 100,
        **extra,
    }


@pytest.fixture(autouse=True)
def admit(monkeypatch):
    monkeypatch.setattr(data, "check_archive", lambda value: value)


def test_old_directory_calls_rejected_before_source_read():
    called = []
    with pytest.raises(ValueError):
        data.batch_lookup(
            lambda n: called.append(n) or archive(n), None, {"queries": [query()]}
        )
    assert called == []


def test_filter_vocabulary_is_shared_once_per_batch_not_repeated_per_original_page():
    result = data.batch_lookup(
        lambda n: archive(n),
        None,
        {
            "queries": [
                query(round_number=n, mode="records", evidence_ids=["E3"])
                for n in range(1, 5)
            ]
        },
    )
    assert result["filter_catalog"] == {
        "kinds": sorted(data.RECORD_KINDS),
        "accesses": sorted(data.ADMITTED_ACCESS),
    }
    assert result["filter_semantics"] == data.FILTER_SEMANTICS
    for page in result["pages"]:
        assert "filter_catalog" not in page and "filter_semantics" not in page
        assert page["applied_filter"]["evidence_ids"] == ["E3"]
        assert (
            page["source_policies"]
            == archive(page["round"])["context"]["model_input"]["source_policies"]
        )


def test_schema_and_runtime_reject_five_queries_before_loading():
    args = {"queries": [query(mode="records", round_number=n) for n in range(1, 6)]}
    with pytest.raises(ValueError):
        contract.check(args, data.BATCH_SCHEMA)
    with pytest.raises(ValueError):
        data.batch_lookup(lambda _: pytest.fail("must not load"), None, args)


def test_twenty_rounds_can_receive_exact_originals_across_five_batches():
    exposed = []
    for start in range(1, 21, 4):
        numbers = range(start, start + 4)
        result = data.batch_lookup(
            lambda n: archive(n),
            None,
            {
                "queries": [
                    query(round_number=n, mode="records", evidence_ids=["E3"])
                    for n in numbers
                ]
            },
        )
        assert len(data.canonical(result)) <= 32768
        for page in result["pages"]:
            assert page["records"][0]["record"]["type"] == "grenade_throw"
            assert page["prepared_evidence_ids"] == ["E3"]
            assert (
                page["source_policies"]
                == archive(page["round"])["context"]["model_input"]["source_policies"]
            )
            exposed.append(page["round"])
    assert exposed == list(range(1, 21))


def test_records_filter_pagination_preserves_every_original_and_condition():
    a = archive()
    a["context"]["model_input"]["records"][0]["condition"] = "Only if communicated"
    args = query(mode="records", limit=2)
    received = []
    while True:
        page = data.batch_lookup(lambda _: a, None, {"queries": [args]})["pages"][0]
        received.extend(page["records"])
        if not page["more"]:
            break
        args = {**args, "cursor": page["next_cursor"]}
    assert [r["evidence_id"] for r in received] == ["E1", "E2", "E3", "E4", "E5"]
    assert received[0]["condition"] == "Only if communicated"
    assert [r["record"] for r in received] == [
        {**r["record"], "source": {"reference": f"R{i}"}}
        for i, r in enumerate(a["context"]["model_input"]["records"])
    ]


def test_future_round_and_tick_rejected():
    active = archive(purpose="judgment", cut=103)
    with pytest.raises(ValueError):
        data.batch_lookup(
            lambda _: pytest.fail("future source must not load"),
            active,
            {"queries": [query(round_number=4, mode="records")]},
        )
    with pytest.raises(ValueError):
        data.batch_lookup(
            lambda _: archive(),
            active,
            {"queries": [query(mode="records", before_tick=105)]},
        )


def test_unknown_filter_rejected_before_reading():
    with pytest.raises(ValueError):
        data.batch_lookup(
            lambda _: pytest.fail("bad kind must not load"),
            None,
            {"queries": [query(mode="records", kinds=["self_action"])]},
        )


def test_prompt_schema_only_exposes_originals_and_keeps_native_caps():
    body = contract.request(
        "discovery", {"round_count": 20}, contract.discovery_schema(range(1, 21))
    )
    params = body["tools"][0]["parameters"]["properties"]["queries"]
    assert params["maxItems"] == 4
    assert params["items"]["properties"]["mode"]["enum"] == ["records"]
    assert contract.CAPS == {"discovery": 250000, "screening": 200000,
                             "selection": 200000, "judgment": 70000, "summary": 40000}
    assert str(contract.BUDGET) == "0.50" and contract.CALL_CAP == 14


def test_no_records_fitting_never_claims_exposure_or_truncates_exact_ids():
    a = archive()
    a["context"]["model_input"]["records"][2]["record"]["large"] = "x" * 40000
    page = data.batch_lookup(
        lambda _: a, None, {"queries": [query(mode="records", evidence_ids=["E3"])]}
    )["pages"][0]
    assert page["status"] == "deferred" and page["more"] is True
    assert (
        page["records"] == page["prepared_evidence_ids"] == []
        and page["originals_prepared"] is False
    )
    assert page["deferred_reason"] == "original_exceeds_page_budget"
    assert page["required_page_bytes"] > 40000 and page["next_cursor"] is not None


def test_exact_originals_paginate_without_truncation_across_budget_changes():
    a = archive()
    for row in a["context"]["model_input"]["records"]:
        row["record"]["payload"] = "x" * 1600
    q = query(mode="records", evidence_ids=["E1", "E2", "E3", "E4", "E5"])
    pages = [data.lookup(lambda _: a, None, q, max_bytes=6000)]
    assert pages[0]["status"] == "partial" and 0 < len(pages[0]["records"]) < 5
    while pages[-1]["more"]:
        q = {**q, "cursor": pages[-1]["next_cursor"]}
        pages.append(data.lookup(lambda _: a, None, q, max_bytes=4000))
        assert len(pages) <= 6
    records = [r for page in pages for r in page["records"]]
    assert [r["evidence_id"] for r in records] == ["E1", "E2", "E3", "E4", "E5"]
    assert all(r["record"]["payload"] == "x" * 1600 for r in records)
    assert all(
        p["source_policies"] == a["context"]["model_input"]["source_policies"]
        for p in pages
    )
    assert pages[-1]["status"] == "complete" and pages[-1]["next_cursor"] is None


def test_four_exact_queries_exceeding_whole_batch_return_partial_originals():
    a = archive()
    for row in a["context"]["model_input"]["records"]:
        row["record"]["payload"] = "x" * 2400
    q = query(mode="records", evidence_ids=["E1", "E2", "E3", "E4", "E5"])
    result = data.batch_lookup(
        lambda _: a, None, {"queries": [deepcopy(q) for _ in range(4)]}
    )
    assert len(data.canonical(result)) <= 32768
    assert len(result["pages"]) == 4
    assert all(p["status"] == "partial" and p["more"] for p in result["pages"])
    assert all(0 < len(p["records"]) < 5 for p in result["pages"])


def test_deferred_offset_does_not_advance_and_larger_budget_can_recover():
    a = archive()
    a["context"]["model_input"]["records"][2]["record"]["payload"] = "x" * 7000
    q = query(mode="records", evidence_ids=["E3"])
    first = data.lookup(lambda _: a, None, q, max_bytes=4000)
    assert first["status"] == "deferred" and first["prepared_evidence_ids"] == []
    second = data.lookup(
        lambda _: a, None, {**q, "cursor": first["next_cursor"]}, max_bytes=12000
    )
    assert second["status"] == "complete" and second["prepared_evidence_ids"] == ["E3"]
    assert second["records"][0]["record"]["payload"] == "x" * 7000


def test_metadata_too_large_returns_explicit_zero_exposure_without_policies():
    a = archive()
    a["context"]["model_input"]["source_policies"]["large"] = "p" * 20000
    q = query(mode="records", evidence_ids=["E3"])
    result = data.batch_lookup(lambda _: a, None, {"queries": [q] * 4}, max_bytes=8192)
    assert len(data.canonical(result)) <= 8192
    for page in result["pages"]:
        assert page["status"] == "deferred" and page["metadata_omitted"] is True
        assert page["prepared_evidence_ids"] == page["records"] == []
        assert page["deferred_reason"] == "metadata_exceeds_page_budget"
        assert "source_policies" not in page


def test_unknown_exact_id_is_not_hidden_behind_partial_or_deferred_page():
    a = archive()
    a["context"]["model_input"]["records"][0]["record"]["large"] = "x" * 40000
    with pytest.raises(ValueError, match="unknown|unavailable"):
        data.lookup(
            lambda _: a,
            None,
            query(mode="records", evidence_ids=["E1", "E99999"]),
            max_bytes=4000,
        )


@pytest.mark.parametrize("change", ["ids", "source", "active_cut", "limit"])
def test_exact_cursor_remains_bound_to_full_source_query_and_cut(change):
    a = archive()
    for row in a["context"]["model_input"]["records"]:
        row["record"]["payload"] = "x" * 1600
    q = query(mode="records", evidence_ids=["E1", "E2", "E3", "E4", "E5"])
    first = data.lookup(lambda _: a, None, q, max_bytes=5000)
    q = {**q, "cursor": first["next_cursor"]}
    active = None
    if change == "ids":
        q["evidence_ids"] = list(reversed(q["evidence_ids"]))
    elif change == "source":
        a["archive_sha256"] = "changed-source"
    elif change == "active_cut":
        active = deepcopy(a)
        active["context"]["model_input"]["purpose"] = "judgment"
    else:
        q["limit"] = 99
    with pytest.raises(ValueError, match="cursor"):
        data.lookup(lambda _: a, active, q, max_bytes=8000)


def test_explicit_budget_cannot_exceed_frozen_batch_maximum():
    with pytest.raises(ValueError):
        data.batch_lookup(
            lambda _: pytest.fail("budget checked before load"),
            None,
            {"queries": [query(mode="records")]},
            max_bytes=32769,
        )


def test_cursor_can_shrink_with_budget_without_skipping_or_repeating_originals():
    a = archive()
    for row in a["context"]["model_input"]["records"]:
        row["record"]["payload"] = "z" * 6500
    args = query(mode="records")
    first = data.batch_lookup(lambda _: a, None, {"queries": [args]})["pages"][0]
    assert first["more"]
    second_args = {**args, "cursor": first["next_cursor"]}
    second = data.batch_lookup(
        lambda _: a, None, {"queries": [second_args]}, max_bytes=16384
    )["pages"][0]
    assert not second["more"]
    assert first["prepared_evidence_ids"] + second["prepared_evidence_ids"] == [
        "E1",
        "E2",
        "E3",
        "E4",
        "E5",
    ]
    with pytest.raises(ValueError):
        data.batch_lookup(
            lambda _: a,
            None,
            {"queries": [{**second_args, "kinds": ["player_state", "event"]}]},
            max_bytes=16384,
        )


@pytest.mark.parametrize("change", ["source", "active_cut", "availability_filter"])
def test_shrinking_cursor_rejects_changed_binding_even_when_rows_and_offset_remain_valid(
    change,
):
    a = archive()
    for row in a["context"]["model_input"]["records"]:
        row["record"]["payload"] = "z" * 6500
    q = query(mode="records")
    first = data.batch_lookup(lambda _: a, None, {"queries": [q]})["pages"][0]
    q["cursor"] = first["next_cursor"]
    active = None
    if change == "source":
        a["archive_sha256"] = "another-source"
    elif change == "active_cut":
        active = deepcopy(a)
        active["context"]["model_input"]["purpose"] = "judgment"
    else:
        q["from_tick"] = 99  # all five rows still eligible, different query
    with pytest.raises(ValueError, match="cursor"):
        data.batch_lookup(lambda _: a, active, {"queries": [q]}, max_bytes=16384)
