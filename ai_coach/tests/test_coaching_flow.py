"""Causal coaching orchestration with injected clients; no HTTP or credentials."""

from copy import deepcopy
from decimal import Decimal
import pytest
from ai_coach.coaching import flow, contracts as contract, evidence as data
from ai_coach.coaching.contracts import (
    request,
    discovery_schema,
    canonical,
    strict_json,
)


def real_archive(number, *, purpose="discovery", cut_offset=3):
    """Independent small source through the maintained factual producer."""
    from ai_coach.interpretation.replay_player_evidence import build_player_evidence
    from ai_coach.interpretation.replay_player_match import archive_round
    from ai_coach.tests.test_replay_player_evidence import source, ROSTER

    data = source()
    start = number * 100

    def date(value, tick):
        if isinstance(value, dict):
            return {
                key: tick
                if key in ("tick", "observation_tick", "availability_tick")
                else date(item, tick)
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [date(item, tick) for item in value]
        return value

    data.update(
        round=number, tick=start + cut_offset, availability_tick=start + cut_offset
    )
    frames = [
        date(data["frame"], tick) for tick in range(start, start + cut_offset + 1)
    ]
    data.update(frame=deepcopy(frames[-1]), frames=frames)
    active = build_player_evidence(
        data,
        ROSTER,
        target_player_id="9",
        source_alias="coach-fixture",
        purpose=purpose,
        public_deaths_complete=True,
    )
    descriptor = {
        "round": number,
        "start_tick": start,
        "end_tick": start + 3,
        "side": "T",
        "roster": deepcopy(ROSTER),
        "target_label": "T3",
    }
    return archive_round(active, descriptor, target_id="9", source_sha256="c" * 64)


class Fake:
    def __init__(self, replies):
        self.replies = iter(replies)
        self.posts = []
        self.closed = False
        self.read_bytes = 0
        self.events = []

    def post(self, path, body):
        self.posts.append((path, deepcopy(body)))
        if path == "/responses/input_tokens":
            return {"object": "response.input_tokens", "input_tokens": 100}
        value = next(self.replies)
        if isinstance(value, BaseException):
            raise value
        return value

    def close(self):
        self.closed = True


def output(value=None, calls=None, **extra):
    result = {
        "model": contract.MODEL,
        "status": "completed",
        "service_tier": "default",
        "usage": {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120},
        "output": calls
        or [
            {
                "type": "message",
                "content": [
                    {
                        "type": "output_text",
                        "text": contract.canonical(value or {}).decode(),
                    }
                ],
            }
        ],
    }
    result.update(extra)
    return result


def model_payload(body):
    """The fake reader interprets the actual independently encoded originals."""
    from ai_coach.coaching.survey_transport import restore_survey
    value = strict_json(body['input'][1]['content'])
    return restore_survey(value) if 'encoding' in value else value


def test_cycle_meter_restores_all_costs_and_enforces_aggregate_quotas():
    old = flow.Meter()
    old.counts = old.generations = 13
    old.measured = Decimal("0.12")
    old.estimate = Decimal("0.09")
    meter = flow.Meter(prior=old.report())
    meter.begin_count()
    reserve = meter.reserve("discovery")
    with pytest.raises(ValueError, match="count quota"):
        meter.begin_count()
    with pytest.raises(ValueError, match="quota or budget"):
        meter.reserve("discovery")
    assert meter.counts == meter.generations == 14
    assert meter.measured == old.measured and meter.estimate == old.estimate
    assert meter.held == reserve
    assert meter.report()["counter_provision_usd"] == "0.10"


def test_cycle_meter_cannot_reset_previous_spend_or_unresolved_reserve():
    old = flow.Meter()
    old.measured = Decimal("0.38")
    old.held = Decimal("0.01")
    meter = flow.Meter(prior=old.report())
    with pytest.raises(ValueError, match="quota or budget"):
        meter.reserve("discovery")
    assert meter.report() == old.report()


@pytest.mark.parametrize(
    "field,value",
    [
        ("count_attempts", True),
        ("generation_attempts", -1),
        ("model_cost_upper_usd", "-0.01"),
        ("standard_estimate_usd", "NaN"),
        ("unresolved_reserve_usd", "Infinity"),
        ("counter_provision_usd", "0"),
        ("operational_commitment_usd", "0"),
    ],
)
def test_cycle_meter_rejects_invalid_prior(field, value):
    prior = flow.Meter().report()
    prior[field] = value
    with pytest.raises(ValueError):
        flow.Meter(prior=prior)


def test_cycle_checkpoints_precede_http_and_settle_before_final_validation(tmp_path):
    history = []

    class Observe(Fake):
        def post(self, path, value):
            if path == "/responses/input_tokens":
                assert history[-1]["count_attempts"] == 1
            else:
                assert history[-1]["generation_attempts"] == 1
                assert Decimal(history[-1]["unresolved_reserve_usd"]) > 0
            return super().post(path, value)

    fake = Observe([output({"done": True})])
    meter = flow.Meter(on_change=lambda report: history.append(deepcopy(report)))

    def validate(*args):
        assert Decimal(history[-1]["unresolved_reserve_usd"]) == 0
        assert Decimal(history[-1]["model_cost_upper_usd"]) > 0

    flow.run_stage(
        "discovery",
        body(),
        tmp_path / "D",
        meter,
        lambda _: fake,
        lambda *args: pytest.fail("no tool"),
        validate,
        lambda: None,
    )
    assert len(history) == 3


def query(number=3):
    return {
        "round_number": number,
        "mode": "records",
        "evidence_ids": ["E3"],
        "kinds": [],
        "accesses": [],
        "from_tick": None,
        "before_tick": None,
        "cursor": None,
        "limit": 12,
    }


def call(number, rounds=(3,)):
    return {
        "type": "function_call",
        "name": "read_match_evidence_batch",
        "call_id": f"b{number}",
        "arguments": canonical({"queries": [query(n) for n in rounds]}).decode(),
    }


def body():
    return request("discovery", {"round_count": 20}, discovery_schema(range(1, 21)))


def page(args, *, size=None):
    pages = [
        {
            "round": q["round_number"],
            "archive_ref": f"hash{q['round_number']}",
            "prepared_evidence_ids": ["E3"],
            "records": [{"evidence_id": "E3", "kind": "event"}],
            "status": "partial",
            "pending_evidence_ids": [],
            "more": True,
            "next_cursor": "pending",
            "total_for_filter": 9,
        }
        for q in args["queries"]
    ]
    value = {"pages": pages, "padding": ""}
    if size is not None:
        value["padding"] = "x" * (size - len(canonical(value)))
        assert len(canonical(value)) == size
    return value


def receipt(tmp_path):
    return strict_json((tmp_path / "D/stage-receipt.json").read_bytes())


def sent(fake):
    return [b for p, b in fake.posts if p == "/responses"]


def test_cumulative_discovery_budget_forces_final_without_pruning(tmp_path):
    fake = Fake(
        [
            output(calls=[call(1), call(2)]),
            output(calls=[call(3), call(4)]),
            output({"done": True}),
        ]
    )
    allowances = []

    def tool(args, *, max_bytes=None):
        allowances.append(max_bytes)
        return page(args, size=max_bytes or 32768)

    value, exposure = flow.run_stage(
        "discovery",
        body(),
        tmp_path / "D",
        flow.Meter(),
        lambda _: fake,
        tool,
        lambda *args: None,
        lambda: None,
    )
    results = sent(fake)
    tool_items = [
        x for x in results[-1]["input"] if x.get("type") == "function_call_output"
    ]
    assert sum(len(x["output"].encode()) for x in tool_items) <= 98304
    assert allowances == [32768, 32768, 16384, 16384]
    assert results[-1]["tool_choice"] == "none"
    assert len(tool_items) == 4  # previously delivered evidence is never pruned
    assert value == {"done": True} and exposure == {(3, "E3"): "hash3"}
    r = receipt(tmp_path)
    assert r["tool_bytes_used"] == 98304 and r["tool_bytes_remaining"] == 0
    assert r["forced_final_reason"] == "retrieval_budget"
    assert r["history_tool_bytes"] > r["tool_bytes_used"]
    assert r["history_added_bytes"] > r["history_tool_bytes"]


def test_judgment_smaller_budget_finishes_before_turn_cap(tmp_path):
    fake = Fake([output(calls=[call(1), call(2)]), output({"done": True})])
    allowances = []

    def tool(args, *, max_bytes=None):
        allowances.append(max_bytes)
        return page(args, size=max_bytes or 32768)

    flow.run_stage(
        "judgment",
        body(),
        tmp_path / "D",
        flow.Meter(),
        lambda _: fake,
        tool,
        lambda *args: None,
        lambda: None,
    )
    assert allowances == [16384, 16384]
    assert sent(fake)[-1]["tool_choice"] == "none"
    assert receipt(tmp_path)["tool_bytes_used"] == 32768


def test_remaining_twelve_k_finishes_before_offering_two_unusable_calls(tmp_path):
    fake = Fake([output(calls=[call(1)]), output({"done": True})])
    allowances = []

    def tool(args, *, max_bytes):
        allowances.append(max_bytes)
        return page(args, size=20768)

    flow.run_stage(
        "judgment",
        body(),
        tmp_path / "D",
        flow.Meter(),
        lambda _: fake,
        tool,
        lambda *args: None,
        lambda: None,
    )
    r = receipt(tmp_path)
    assert allowances == [32768] and r["tool_bytes_remaining"] == 12000
    assert sent(fake)[-1]["tool_choice"] == "none"
    assert r["forced_final_reason"] == "retrieval_budget"


def test_oversized_tool_is_not_admitted_or_exposed(tmp_path):
    fake = Fake([output(calls=[call(1)])])
    meter = flow.Meter()
    with pytest.raises(ValueError, match="byte quota"):
        flow.run_stage(
            "discovery",
            body(),
            tmp_path / "D",
            meter,
            lambda _: fake,
            lambda args, max_bytes=32768: page(args, size=max_bytes + 1),
            lambda *args: pytest.fail("no reading"),
            lambda: None,
        )
    r = receipt(tmp_path)
    assert r["exposure"] == r["prepared_exposure"] == []
    assert r["executed_tools"] == 0 and r["tool_bytes_used"] == 0
    assert meter.counts == meter.generations == 1 and fake.closed


def test_failed_delivery_keeps_budget_and_prepared_exposure(tmp_path):
    fake = Fake([output(calls=[call(1)]), RuntimeError("transport unavailable")])
    meter = flow.Meter()
    with pytest.raises(RuntimeError):
        flow.run_stage(
            "discovery",
            body(),
            tmp_path / "D",
            meter,
            lambda _: fake,
            lambda args, **kwargs: page(args),
            lambda *args: None,
            lambda: None,
        )
    r = receipt(tmp_path)
    assert r["exposure"] == [] and r["confirmed_queries"] == []
    assert r["prepared_exposure"] == r["attempted_exposure"]
    assert len(r["prepared_exposure"]) == 1 and r["tool_bytes_used"] > 0
    assert meter.held > 0 and fake.closed


def test_deferred_query_can_continue_without_claiming_unseen_originals(tmp_path):
    fake = Fake(
        [output(calls=[call(1)]), output(calls=[call(2)]), output({"done": True})]
    )
    results = []

    def tool(args, **kwargs):
        value = page(args)
        if not results:
            value["pages"][0].update(
                status="deferred",
                records=[],
                prepared_evidence_ids=[],
                pending_evidence_ids=["E3"],
                deferred_reason="complete_record_exceeds_page_budget",
                required_page_bytes=9000,
            )
        results.append(value)
        return value

    _, exposed = flow.run_stage(
        "discovery",
        body(),
        tmp_path / "D",
        flow.Meter(),
        lambda _: fake,
        tool,
        lambda *args: None,
        lambda: None,
    )
    r = receipt(tmp_path)
    assert exposed == {(3, "E3"): "hash3"}
    assert r["confirmed_queries"][0]["status"] == "deferred"
    assert r["confirmed_queries"][0]["prepared_evidence_ids"] == []
    assert r["confirmed_queries"][0]["pending_evidence_ids"] == ["E3"]
    assert r["confirmed_queries"][0]["required_page_bytes"] == 9000
    assert r["tool_bytes_used"] == sum(len(canonical(v)) for v in results)


def test_deferred_page_cannot_expose_records(tmp_path):
    fake = Fake([output(calls=[call(1)])])

    def tool(args, **kwargs):
        value = page(args)
        value["pages"][0]["status"] = "deferred"
        return value

    with pytest.raises(ValueError, match="deferred page"):
        flow.run_stage(
            "discovery",
            body(),
            tmp_path / "D",
            flow.Meter(),
            lambda _: fake,
            tool,
            lambda *args: None,
            lambda: None,
        )
    assert receipt(tmp_path)["prepared_exposure"] == []


def test_native_cap_still_stops_before_generation_and_marks_unconfirmed(tmp_path):
    class CountFailure(Fake):
        def post(self, path, value):
            if path == "/responses/input_tokens" and len(self.posts) >= 2:
                self.posts.append((path, deepcopy(value)))
                return {"object": "response.input_tokens", "input_tokens": 250001}
            return super().post(path, value)

    fake = CountFailure([output(calls=[call(1)])])
    meter = flow.Meter()
    with pytest.raises(ValueError, match="native count"):
        flow.run_stage(
            "discovery",
            body(),
            tmp_path / "D",
            meter,
            lambda _: fake,
            lambda args, **kwargs: page(args),
            lambda *args: None,
            lambda: None,
        )
    r = receipt(tmp_path)
    assert len(sent(fake)) == 1 and meter.counts == 2 and meter.generations == 1
    assert r["exposure"] == r["attempted_exposure"] == []
    assert len(r["prepared_exposure"]) == 1


def test_twenty_rounds_can_deliver_originals_in_five_small_batches(tmp_path):
    groups = [tuple(range(i, i + 4)) for i in range(1, 21, 4)]
    fake = Fake(
        [
            output(calls=[call(1, groups[0]), call(2, groups[1])]),
            output(calls=[call(3, groups[2]), call(4, groups[3])]),
            output(calls=[call(5, groups[4])]),
            output({"done": True}),
        ]
    )
    value, exposure = flow.run_stage(
        "discovery",
        body(),
        tmp_path / "D",
        flow.Meter(),
        lambda _: fake,
        lambda args, **kwargs: page(args),
        lambda *args: None,
        lambda: None,
    )
    assert len(exposure) == 20 and value == {"done": True}
    r = receipt(tmp_path)
    assert r["query_count"] == r["confirmed_query_count"] == 20
    assert r["executed_tools"] == 5 and r["turns"] == 4
    assert sent(fake)[-1]["tool_choice"] == "none"


def test_tools_after_forced_final_are_rejected_without_next_lookup(tmp_path):
    fake = Fake([output(calls=[call(1)]), output(calls=[call(2)])])
    calls = []

    def tool(args, *, max_bytes=None):
        calls.append(args)
        return page(args, size=max_bytes or 32768)

    with pytest.raises(ValueError, match="final-turn"):
        flow.run_stage(
            "judgment",
            body(),
            tmp_path / "D",
            flow.Meter(),
            lambda _: fake,
            tool,
            lambda *args: None,
            lambda: None,
        )
    assert (
        len(calls) == 1
        and receipt(tmp_path)["forced_final_reason"] == "retrieval_budget"
    )


@pytest.mark.parametrize("rounds", [(1, 2, 3, 4, 5), (3,)])
def test_invalid_batch_rejected_before_any_lookup(tmp_path, rounds):
    invalid = call(1, rounds)
    if len(rounds) == 1:
        args = strict_json(invalid["arguments"])
        args["queries"][0]["mode"] = "directory"
        invalid["arguments"] = canonical(args).decode()
    fake = Fake([output(calls=[invalid])])
    with pytest.raises(ValueError):
        flow.run_stage(
            "discovery",
            body(),
            tmp_path / "D",
            flow.Meter(),
            lambda _: fake,
            lambda *args, **kwargs: pytest.fail(
                "invalid arguments must not load sources"
            ),
            lambda *args: None,
            lambda: None,
        )
    assert receipt(tmp_path)["executed_tools"] == 0


def test_small_results_charge_actual_bytes_not_allocated_allowance(tmp_path):
    fake = Fake([output(calls=[call(1), call(2)]), output({"done": True})])
    flow.run_stage(
        "judgment",
        body(),
        tmp_path / "D",
        flow.Meter(),
        lambda _: fake,
        lambda args, **kwargs: page(args),
        lambda *args: None,
        lambda: None,
    )
    r = receipt(tmp_path)
    assert r["tool_bytes_used"] == sum(a["result_bytes"] for a in r["tool_allocations"])
    assert r["tool_bytes_used"] < sum(
        a["allowance_bytes"] for a in r["tool_allocations"]
    )
    assert sent(fake)[-1]["tool_choice"] == "auto"


class SweepStore:
    """Real individual archives, injected storage only; no admission stubs."""
    participant_ref = "M9"
    source_alias = "coach-fixture"

    def __init__(self):
        self.rounds = {number: real_archive(number) for number in range(1, 21)}
        self.round_numbers = tuple(self.rounds)
        self.index = {"rounds": [a["descriptor"] for a in self.rounds.values()]}

    def load(self, number):
        return self.rounds[number]

    def verify_initial(self, value):
        assert value["round_numbers"] == list(self.round_numbers)
        return {"rounds": len(self.round_numbers)}


def screening_response(units, *, insufficient=False, candidate=None):
    dispositions = []
    for unit in units:
        decision = candidate and candidate["round"] == unit["round"] and candidate["decision_evidence_id"] in unit["prepared_evidence_ids"]
        dispositions.append({
            "unit_key": unit["unit_key"],
            "status": "insufficient" if insufficient else "candidate" if decision else "no_candidate",
            "cited_evidence_ids": [] if insufficient else [candidate["decision_evidence_id"]] if decision else unit["prepared_evidence_ids"][:1],
            "limits": ["Synthetic contract exercise; no tactical quality claim."],
        })
    return {"dispositions": dispositions, "candidates": [candidate] if candidate else [],
            "limits": ["Synthetic test."]}


def test_index_only_zero_is_explicitly_insufficient_not_good_play(tmp_path):
    store = SweepStore()

    class InsufficientClient(Fake):
        def __init__(self):
            super().__init__([])

        def post(self, path, request):
            if path == "/responses/input_tokens":
                return super().post(path, request)
            self.posts.append((path, deepcopy(request)))
            assert request["text"]["format"]["name"] == "coach_screening"
            payload = model_payload(request)
            return output(screening_response(payload["units"], insufficient=True))

    fake = InsufficientClient()
    result = flow.run_match(
        store, {"round_numbers": list(store.round_numbers)}, tmp_path / "match",
        lambda _: fake, lambda: None,
        lambda *args: pytest.fail("unresolved screening cannot start a judgment"),
        lambda *args: pytest.fail("unresolved screening cannot start a judgment"),
    )
    assert result["status"] == "incomplete", result
    assert result["analysis_status"] == "insufficient_review"
    assert result["rounds_with_originals"] == 20 and result["rounds_index_only"] == []
    assert result["judgments_completed"] == 0 and result["priorities"] == []
    assert result["exhaustive_review_verified"] is False
    assert len(sent(fake)) == 5 and fake.closed


def test_explicit_one_turn_stage_disables_tools_before_first_request(tmp_path):
    fake = Fake([output({"done": True})])
    flow.run_stage(
        "judgment",
        body(),
        tmp_path / "D",
        flow.Meter(),
        lambda _: fake,
        lambda *a, **kw: pytest.fail("no lookup allowed"),
        lambda *args: None,
        lambda: None,
        max_turns=1,
    )
    assert len(sent(fake)) == 1 and sent(fake)[0]["tool_choice"] == "none"
    assert receipt(tmp_path)["stage_turn_cap"] == 1
    assert receipt(tmp_path)["forced_final_reason"] == "turn_cap"
    assert "including this one: 1." in sent(fake)[0]["input"][-1]["content"]


@pytest.mark.parametrize("max_turns", [0, -1, True, 1.5])
def test_invalid_effective_stage_cap_rejected_before_client(tmp_path, max_turns):
    with pytest.raises(ValueError, match="turn cap"):
        flow.run_stage(
            "judgment",
            body(),
            tmp_path / "D",
            flow.Meter(),
            lambda _: pytest.fail("no client"),
            lambda *args: None,
            lambda *args: None,
            lambda: None,
            max_turns=max_turns,
        )


def test_prior_five_calls_reject_incomplete_full_sweep_before_any_client(tmp_path):
    """5 old + 5 screening + selection + 3 judgment + synthesis cannot fit 14."""
    store = SweepStore()
    old = flow.Meter()
    old.counts = old.generations = 5
    old.measured, old.estimate = Decimal("0.06"), Decimal("0.0329")
    meter = flow.Meter(prior=old.report())
    before = meter.report()
    constructed = []

    def factory(path):
        constructed.append(path)
        pytest.fail("insufficient aggregate quota must stop before client")

    result = flow.run_match(
        store, {"round_numbers": list(store.round_numbers)}, tmp_path / "match",
        factory,
        lambda: None,
        lambda *args: pytest.fail("no causal compilation before feasible scheduling"),
        lambda *args: pytest.fail("no judgment before feasible scheduling"),
        meter=meter,
    )
    assert result["status"] in {"stopped", "incomplete"}, result
    assert result["count_attempts"] == result["generation_attempts"] == 5
    assert result["run_attempt_counts"] == result["run_attempt_generations"] == 0
    assert result["priorities"] == [] and result["judgments_completed"] == 0
    assert constructed == []
    assert meter.report() == before


@pytest.mark.parametrize("assessment", ["abstain", "maintain", "change"])
def test_full_twenty_round_flow_connects_real_context_and_earlier_window(
    tmp_path, assessment, monkeypatch
):
    store = SweepStore()
    rounds = store.rounds
    archive = rounds[13]
    own = [(f"E{i + 1}", row["availability_tick"])
           for i, row in enumerate(archive["context"]["model_input"]["records"])
           if row["kind"] == "player_state" and row["access"] == "self_state"]
    by_tick = {tick: eid for eid, tick in own}
    first, last = by_tick[1300], by_tick[1303]
    secret = "RETROSPECTIVE_FUTURE_MUST_NOT_ENTER_JUDGMENT"
    candidate = {"candidate_id": "C13", "round": 13,
                 "decision_evidence_id": first,
                 "observed_start_evidence_id": first,
                 "observed_end_evidence_id": last,
                 "decision_support_evidence_ids": [first],
                 "execution_observation_evidence_ids": [first, last],
                 "why_review": secret}

    class Client(Fake):
        def __init__(self):
            super().__init__([])
            self.judgment_payload = None

        def post(self, path, body):
            kind = body["text"]["format"]["name"]
            if path == "/responses/input_tokens":
                return super().post(path, body)
            self.posts.append((path, deepcopy(body)))
            payload = model_payload(body)
            if kind == "coach_screening":
                selected = candidate if 13 in {unit["round"] for unit in payload["units"]} else None
                return output(screening_response(payload["units"], candidate=selected))
            if kind == "coach_selection":
                pool = payload["candidates"]
                assert len(pool) == 1
                ids = [entry["candidate_id"] for entry in pool]
                return output({"considered_candidate_ids": ids, "selected_ids": ids,
                               "limits": ["Synthetic test."]})
            if kind == "coach_judgment":
                self.judgment_payload = payload
                assert secret not in canonical(body).decode()
                assert payload["review_scope"] == {
                    "mode": "instant",
                    "start_tick": 1300,
                    "end_tick": 1300,
                }
                assert (
                    payload["cut_tick"] == 1300 and "1300" in payload["review_question"]
                )
                records = payload["decision_context"]["records"]
                assert any(r["availability_tick"] == 1300 for r in records)
                assert all(r["availability_tick"] <= 1300 for r in records)
                assert "model_received_ids" not in payload["decision_context"]
                eid = next(
                    r["evidence_id"]
                    for r in records
                    if r["kind"] == "player_state" and r["access"] == "self_state"
                )
                value = {
                    "schema_id": "stratai.coach_judgment@1",
                    "case_id": "J01",
                    "round": 13,
                    "cut_tick": 1300,
                    "interpretation": {
                        "text": "Synthetic factual state.",
                        "evidence_ids": [eid],
                        "dependencies": [],
                        "uncertainty": ["No tactical verdict in fixture."],
                    },
                    "assessment": assessment,
                    "recommendations": [],
                    "limits": ["Synthetic test."],
                }
                if assessment == "change":
                    value["recommendations"] = [
                        {
                            "actor_label": "T3",
                            "at_tick": 1300,
                            "action": "Synthetic action.",
                            "rationale": "Schema and provenance test only.",
                            "alternatives": [],
                            "evidence_ids": [eid],
                            "dependencies": [],
                        }
                    ]
                return output(value)
            assert kind == "coach_summary" and assessment == "change"
            assert (
                "overviews" not in payload and secret not in canonical(payload).decode()
            )
            return output(
                {
                    "schema_id": "stratai.coach_summary@1",
                    "summary": "Fixture only.",
                    "priorities": [
                        {
                            "case_ids": ["J01"],
                            "reason": "Existing case.",
                            "teaching": "Fixture.",
                        }
                    ],
                    "limits": ["No tactical quality claim."],
                }
            )

    compiled = []

    def compile_context(number, tick):
        compiled.append((number, tick))
        return real_archive(number, purpose="judgment", cut_offset=tick - number * 100)

    fake = Client()
    monkeypatch.setattr('ai_coach.coaching.survey_flow.compile_fresh',
                        lambda store, number, tick: compile_context(number, tick))
    result = flow.run_match(
        store,
        {"round_numbers": list(rounds)},
        tmp_path / "integrated",
        lambda _: fake,
        lambda: None,
    )
    assert result["status"] == "delivered", result
    assert compiled == [(13, 1300)] and result["judgments_completed"] == 1
    assert result["participant_ref"] == "M9" and result["round_count"] == 20
    assert result["rounds_with_originals"] == 20 and result["rounds_index_only"] == []
    assert result["selected_moments"][0]["observed_window"] == {"start_tick": 1300, "end_tick": 1303}
    assert (
        result["exhaustive_review_verified"] is False
        and result["tactical_quality_approved"] is False
    )
    assert result["summary_skipped"] is (assessment != "change")
    stage = strict_json((tmp_path / "integrated/J01/stage-receipt.json").read_bytes())
    prepared = fake.judgment_payload["decision_context"]["prepared_evidence_ids"]
    assert {row["evidence_id"] for row in stage["exposure"]} == set(prepared)
    assert stage["exposure"] == stage["prepared_exposure"]
    assert fake.closed
    assert Decimal(result["unresolved_reserve_usd"]) == 0
    assert (
        result["count_attempts"]
        == result["generation_attempts"]
        == (8 if assessment == "change" else 7)
    )


def test_importing_core_does_not_load_historical_outputs_or_change_search_path():
    import subprocess
    import sys
    from pathlib import Path

    script = """import sys
before = list(sys.path)
import ai_coach.coaching.flow, ai_coach.coaching.evidence, ai_coach.coaching.contracts
assert sys.path == before
loaded = [str(getattr(m, '__file__', '')).replace(chr(92), '/') for m in sys.modules.values()]
assert not any('/outputs/' in p for p in loaded), loaded
"""
    result = subprocess.run(
        [sys.executable, "-B", "-c", script],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr


def test_unresolved_generation_reservation_prevents_another_count():
    old = flow.Meter()
    old.begin_count()
    old.reserve("judgment")
    meter = flow.Meter(prior=old.report())
    with pytest.raises(ValueError, match="reconciliation"):
        meter.begin_count()
    assert meter.report() == old.report()
