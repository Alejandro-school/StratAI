"""Single-shot counted stages with a forced final turn and durable exposure."""

from copy import deepcopy
from decimal import Decimal
import time

from .contracts import (
    canonical,
    digest,
    strict_json,
    parse_response,
    usage_cost,
    MODEL,
    MAX_OUTPUT,
    CAPS,
    TURNS,
    BUDGET,
    COUNT_PROVISION,
    CALL_CAP,
    COUNT_FIELDS,
    upper_cost,
    check,
)
from .evidence import (
    BATCH_MAX_BYTES,
    MIN_BATCH_BYTES,
    MAX_BATCH_QUERIES,
    STAGE_TOOL_BYTES,
)


def save(path, value):
    with path.open("xb") as stream:
        stream.write(value if isinstance(value, bytes) else canonical(value))


class Meter:
    def __init__(self, prior=None, on_change=None):
        self.counts = 0
        self.generations = 0
        self.measured = Decimal(0)
        self.estimate = Decimal(0)
        self.held = Decimal(0)
        self.on_change = on_change
        if prior is not None:
            try:
                for field, attr in (
                    ("count_attempts", "counts"),
                    ("generation_attempts", "generations"),
                ):
                    value = prior[field]
                    if type(value) is not int or not 0 <= value <= CALL_CAP:
                        raise ValueError("invalid prior attempt quota")
                    setattr(self, attr, value)
                for field, attr in (
                    ("model_cost_upper_usd", "measured"),
                    ("standard_estimate_usd", "estimate"),
                    ("unresolved_reserve_usd", "held"),
                ):
                    value = Decimal(prior[field])
                    if not value.is_finite() or value < 0:
                        raise ValueError("invalid prior cycle amount")
                    setattr(self, attr, value)
                if (
                    Decimal(prior["counter_provision_usd"]) != COUNT_PROVISION
                    or Decimal(prior["operational_commitment_usd"])
                    != COUNT_PROVISION + self.measured + self.held
                    or self.generations > self.counts
                    or COUNT_PROVISION + self.measured + self.held > BUDGET
                ):
                    raise ValueError("inconsistent prior cycle commitment")
            except (KeyError, TypeError, ArithmeticError) as error:
                raise ValueError("invalid prior cycle accounting") from error

    def checkpoint(self):
        if self.on_change is not None:
            self.on_change(self.report())

    def begin_count(self):
        if self.counts >= CALL_CAP:
            raise ValueError("aggregate count quota exhausted")
        if self.held > 0:
            raise ValueError(
                "unresolved generation reservation requires reconciliation"
            )
        self.counts += 1
        self.checkpoint()

    def reserve(self, kind):
        amount = upper_cost(CAPS[kind], MAX_OUTPUT)
        if (
            self.generations >= CALL_CAP
            or COUNT_PROVISION + self.measured + self.held + amount > BUDGET
        ):
            raise ValueError("generation quota or budget reserve denied")
        self.held += amount
        self.generations += 1
        self.checkpoint()
        return amount

    def settle(self, reserve, charge, estimate):
        if not 0 <= charge <= reserve or not 0 <= estimate or reserve > self.held:
            raise ValueError("invalid settlement; reservation held")
        self.measured += charge
        self.estimate += estimate
        self.held -= reserve
        self.checkpoint()

    def report(self):
        return {
            "count_attempts": self.counts,
            "generation_attempts": self.generations,
            "model_cost_upper_usd": str(self.measured),
            "standard_estimate_usd": str(self.estimate),
            "unresolved_reserve_usd": str(self.held),
            "counter_provision_usd": str(COUNT_PROVISION),
            "operational_commitment_usd": str(
                COUNT_PROVISION + self.measured + self.held
            ),
            "invoice_reconciled": False,
        }


def run_stage(
    kind,
    original,
    destination,
    meter,
    factory,
    tool,
    validate,
    recheck,
    *,
    initial_exposure=None,
    max_turns=None,
    on_exposure=None,
):
    if max_turns is not None and (type(max_turns) is not int or max_turns < 1):
        raise ValueError("positive integer stage turn cap required")
    turn_cap = TURNS[kind] if max_turns is None else min(TURNS[kind], max_turns)
    destination.mkdir()
    started = time.monotonic()
    clients, exposure, seen = [], {}, set()
    prepared, attempted = dict(initial_exposure or {}), {}
    queries, confirmed_queries = [], 0
    receipt = {
        "kind": kind,
        "status": "stopped",
        "turns": 0,
        "executed_tools": 0,
        "stage_turn_cap": turn_cap,
    }
    body = deepcopy(original)
    tool_bytes, history_tool_bytes = 0, 0
    original_history_bytes = len(canonical(body["input"]))
    allocations = []
    forced_final_reason = None
    try:
        for turn in range(turn_cap):
            recheck()
            if time.monotonic() - started > 1200 or meter.counts >= CALL_CAP:
                raise ValueError("stage deadline or count quota")
            if kind != "summary":
                remaining = STAGE_TOOL_BYTES[kind] - tool_bytes
                # The provider may return two calls. Reserve a complete minimum
                # allocation for both before offering tools on this request.
                forced_final_reason = (
                    "tools_disabled"
                    if not body.get("tools")
                    else "retrieval_budget"
                    if remaining < 2 * MIN_BATCH_BYTES
                    else "turn_cap"
                    if turn == turn_cap - 1
                    else None
                )
                body["tool_choice"] = "none" if forced_final_reason else "auto"
                body["input"].append(
                    {
                        "role": "developer",
                        "content": f"Requests remaining in this stage including this one: {turn_cap - turn}. "
                        f"Original-evidence retrieval bytes remaining: {remaining}. "
                        + (
                            "This is the final request. Return only the supported structured answer; no more tool calls. "
                            "Mark unreviewed or unsupported rounds insufficient; budget exhaustion does not imply good play."
                            if body["tool_choice"] == "none"
                            else f"At most two batch calls, each with up to {MAX_BATCH_QUERIES} original-record queries. "
                            "Use exact IDs or relevant time windows; results share the remaining byte budget. "
                            "Do not mistake incomplete coverage for absence of mistakes."
                        ),
                    }
                )
            folder = destination / f"turn-{turn + 1:02}"
            folder.mkdir()
            save(folder / "request.json", body)
            frozen = digest(body)
            if len(canonical(body)) > 8 * 1024**2:
                raise ValueError("request byte quota")
            client = factory(folder)
            clients.append(client)
            meter.begin_count()
            save(
                folder / "count-attempt.json",
                {"attempt": meter.counts, "request_sha256": frozen},
            )
            count = client.post(
                "/responses/input_tokens",
                {k: body[k] for k in COUNT_FIELDS if k in body},
            )
            save(folder / "count.json", count)
            tokens = count.get("input_tokens")
            if (
                count.get("object") != "response.input_tokens"
                or type(tokens) is not int
                or not 0 < tokens <= CAPS[kind]
            ):
                raise ValueError("native count outside short-context stage cap")
            recheck()
            if digest(body) != frozen:
                raise ValueError("request changed after native count")
            reserve = meter.reserve(kind)
            save(
                folder / "generation-attempt.json",
                {
                    "attempt": meter.generations,
                    "request_sha256": frozen,
                    "reserved_usd": str(reserve),
                },
            )
            attempted.update(prepared)
            response = client.post("/responses", body)
            save(folder / "response.json", response)
            if (
                response.get("model") != MODEL
                or response.get("service_tier") != "default"
            ):
                raise ValueError("unknown model/tier; reservation held")
            _, estimate = usage_cost(response.get("usage", {}), tokens)
            charge = upper_cost(tokens, response["usage"]["output_tokens"])
            meter.settle(reserve, charge, estimate)
            exposure.update(prepared)
            confirmed_queries = len(queries)
            receipt["turns"] += 1
            if on_exposure is not None:
                on_exposure(dict(exposure))
            calls, value = parse_response(response)
            if not calls:
                recheck()
                proof = validate(value, exposure)
                save(destination / "reading.json", value)
                save(destination / "validation.json", proof)
                receipt["status"] = "delivered"
                return value, exposure
            if kind == "summary" or body["tool_choice"] == "none" or len(calls) > 2:
                raise ValueError("unexpected tools or final-turn violation")
            body["input"].extend(deepcopy(response["output"]))
            for ordinal, call in enumerate(calls):
                call_id = call.get("call_id")
                if (
                    call.get("name") != "read_match_evidence_batch"
                    or not isinstance(call_id, str)
                    or not call_id
                    or call_id in seen
                ):
                    raise ValueError("unknown or repeated tool call")
                seen.add(call_id)
                args = strict_json(call["arguments"])
                check(args, body["tools"][0]["parameters"])
                remaining = STAGE_TOOL_BYTES[kind] - tool_bytes
                allowance = min(BATCH_MAX_BYTES, remaining // (len(calls) - ordinal))
                if allowance <= 0:
                    raise ValueError("tool response byte quota exhausted")
                recheck()
                page = tool(args, max_bytes=allowance)
                page_raw = canonical(page)
                if len(page_raw) > allowance:
                    raise ValueError("tool response byte quota")
                tool_bytes += len(page_raw)
                allocations.append(
                    {
                        "call_id": call_id,
                        "allowance_bytes": allowance,
                        "result_bytes": len(page_raw),
                        "accumulated_bytes": tool_bytes,
                    }
                )
                receipt["executed_tools"] += 1
                save(
                    folder / f"tool-{receipt['executed_tools']:02}.json",
                    {"arguments": args, "page": page},
                )
                if len(page["pages"]) != len(args["queries"]):
                    raise ValueError("batch must return one page per requested query")
                for query, result in zip(args["queries"], page["pages"], strict=True):
                    status = result.get("status")
                    if status not in {"complete", "partial", "deferred"}:
                        raise ValueError("unknown lookup recovery status")
                    if status == "deferred" and (
                        result["records"] or result["prepared_evidence_ids"]
                    ):
                        raise ValueError("deferred page cannot expose originals")
                    for eid in result["prepared_evidence_ids"]:
                        prepared[(result["round"], eid)] = result["archive_ref"]
                    queries.append(
                        {
                            "query": query,
                            "round": result["round"],
                            "archive_ref": result["archive_ref"],
                            "more": result["more"],
                            "next_cursor": result["next_cursor"],
                            "total_for_filter": result["total_for_filter"],
                            "status": status,
                            "deferred_reason": result.get("deferred_reason"),
                            "required_page_bytes": result.get("required_page_bytes"),
                            "pending_evidence_ids": result.get(
                                "pending_evidence_ids", []
                            ),
                            "metadata_omitted": result.get("metadata_omitted", False),
                            "prepared_evidence_ids": result["prepared_evidence_ids"],
                        }
                    )
                item = {
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": page_raw.decode("utf-8"),
                }
                # Track wire escaping and delimiters separately from raw page
                # budgets. Neither byte measure substitutes for native tokens.
                history_tool_bytes += len(canonical(item)) + bool(body["input"])
                body["input"].append(item)
        raise ValueError("stage finished without final answer")
    except BaseException as error:
        receipt["failure_class"] = type(error).__name__
        raise
    finally:
        for client in clients:
            try:
                client.close()
            except BaseException as error:
                receipt["status"] = "stopped"
                receipt.setdefault("close_errors", []).append(type(error).__name__)

        def entries(values):
            return [
                {"round": n, "evidence_id": eid, "archive_ref": ref}
                for (n, eid), ref in sorted(values.items())
            ]

        receipt.update(
            seconds=time.monotonic() - started,
            meter=meter.report(),
            tool_byte_cap=STAGE_TOOL_BYTES[kind],
            tool_bytes_used=tool_bytes,
            tool_bytes_remaining=STAGE_TOOL_BYTES[kind] - tool_bytes,
            tool_allocations=allocations,
            forced_final_reason=forced_final_reason,
            history_tool_bytes=history_tool_bytes,
            history_added_bytes=len(canonical(body["input"])) - original_history_bytes,
            exposure=entries(exposure),
            prepared_exposure=entries(prepared),
            attempted_exposure=entries(attempted),
            prepared_queries=queries,
            confirmed_queries=queries[:confirmed_queries],
            query_count=len(queries),
            confirmed_query_count=confirmed_queries,
        )
        save(destination / "stage-receipt.json", receipt)
        if receipt.get("close_errors"):
            raise ValueError("client cleanup failed; no next stage allowed")


def run_match(
    store, initial, destination, factory, recheck, compile_context=None,
    make_judgment_input=None, *, meter=None,
):
    """Complete scheduled screening is mandatory before global selection."""
    from .survey_flow import run_match as run_complete_match
    return run_complete_match(store, initial, destination, factory, recheck,
                              compile_context, make_judgment_input, meter=meter)
