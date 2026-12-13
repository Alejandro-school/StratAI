"""Bounded causal original-record access; preparation never confirms receipt."""

from copy import deepcopy
import base64
import json
import re

from ai_coach.interpretation.replay_player_evidence import ADMITTED_ACCESS, RECORD_KINDS
from ai_coach.interpretation.replay_player_match import check_archive
from ai_coach.interpretation.replay_player_transport import (
    canonical,
    digest,
    _rewrite_references,
)
from .contracts import arr, obj, check


def _archive(load, active, number):
    if type(number) is not int or number < 1:
        raise ValueError("positive round number required")
    if active is not None:
        check_archive(active)
        if (
            active["context"]["model_input"]["purpose"] != "judgment"
            or number > active["round"]
        ):
            raise ValueError("future round or retrospective causal input")
        if number == active["round"]:
            return active
    archive = check_archive(load(number))
    if (
        archive["round"] != number
        or archive["context"]["model_input"]["purpose"] != "discovery"
        or archive["cut_tick"] != archive["end_tick"]
    ):
        raise ValueError("complete round archive required")
    if active is not None and (
        archive["end_tick"] >= active["start_tick"]
        or archive["participant_ref"] != active["participant_ref"]
        or archive["source_alias"] != active["source_alias"]
    ):
        raise ValueError("historical archive outside causal match")
    return archive


FILTER_SEMANTICS = (
    "AND between kind, access and availability interval; OR within each list; "
    "empty lists are unrestricted. Exact evidence IDs cannot be combined with filters. "
    "Repeat the complete query with next_cursor to continue; pending IDs are not exposed originals."
)
LOOKUP_SCHEMA = obj(
    {
        "round_number": {"type": "integer", "minimum": 1},
        "mode": {"type": "string", "enum": ["records"]},
        "evidence_ids": arr(
            {"type": "string", "pattern": "^(H[1-9][0-9]*:)?E[1-9][0-9]*$"}, 0, 12
        ),
        "kinds": arr({"type": "string", "enum": sorted(RECORD_KINDS)}, 0, 32),
        "accesses": arr({"type": "string", "enum": sorted(ADMITTED_ACCESS)}, 0, 32),
        "from_tick": {"type": ["integer", "null"]},
        "before_tick": {"type": ["integer", "null"]},
        "cursor": {"type": ["string", "null"], "maxLength": 2048},
        "limit": {"type": "integer", "minimum": 1, "maximum": 100},
    }
)
MAX_BATCH_QUERIES = 4
BATCH_MAX_BYTES = 32768
MIN_BATCH_BYTES = 8192
STAGE_TOOL_BYTES = {"discovery": 98304, "screening": 0, "selection": 0,
                    "judgment": 32768, "summary": 0}
BATCH_SCHEMA = obj({"queries": arr(deepcopy(LOOKUP_SCHEMA), 1, MAX_BATCH_QUERIES)})


def _validate_query(arguments):
    if isinstance(arguments, dict):
        for name, admitted in (("kinds", RECORD_KINDS), ("accesses", ADMITTED_ACCESS)):
            values = arguments.get(name)
            if isinstance(values, list) and any(
                not isinstance(v, str) or v not in admitted for v in values
            ):
                raise ValueError(
                    f"unknown {name} filter; kind and access are separate dimensions"
                )
    check(arguments, LOOKUP_SCHEMA)
    if any(
        len(arguments[key]) != len(set(arguments[key]))
        for key in ("kinds", "accesses", "evidence_ids")
    ):
        raise ValueError("duplicate lookup filter or evidence ID")


def lookup(load, active, arguments, *, max_bytes=32768):
    """Return complete originals, or an explicit continuation/deferred result.

    The cursor binds the full query and causal source, independently of page
    budget. Every exact ID is admitted before pagination; unavailable IDs and
    malformed/future inputs remain hard errors rather than budget responses.
    """
    _validate_query(arguments)
    if type(max_bytes) is not int or not 1 <= max_bytes <= 32768:
        raise ValueError("lookup byte budget must be between 1 and 32768")
    number = arguments["round_number"]
    archive = _archive(load, active, number)
    packet = archive["context"]["model_input"]
    ids, kinds, accesses = (arguments[k] for k in ("evidence_ids", "kinds", "accesses"))
    low, high = arguments["from_tick"], arguments["before_tick"]
    lower = 0 if low is None else low
    upper = archive["cut_tick"] + 1 if high is None else high
    if (
        type(lower) is not int
        or type(upper) is not int
        or not 0 <= lower < upper <= archive["cut_tick"] + 1
    ):
        raise ValueError("lookup interval outside causal cut")
    if ids and (kinds or accesses or low is not None or high is not None):
        raise ValueError("exact IDs cannot be combined with filters")
    eligible = [
        (i, row)
        for i, row in enumerate(packet["records"])
        if row["recipient_id"] == archive["target_label"]
        and row["access"] in ADMITTED_ACCESS
        and lower <= row["availability_tick"] < upper
        and row["observation_tick"] <= row["availability_tick"] <= archive["cut_tick"]
        and (not kinds or row["kind"] in kinds)
        and (not accesses or row["access"] in accesses)
    ]
    if ids:
        admitted = {f"E{i + 1}": (i, row) for i, row in eligible}
        selected, normalized = [], set()
        for original in ids:
            eid = original
            if eid.startswith("H"):
                prefix = f"H{number}:"
                if (
                    active is None
                    or number >= active["round"]
                    or not eid.startswith(prefix)
                ):
                    raise ValueError("historical ID outside this query")
                eid = eid[len(prefix) :]
            if eid in normalized:
                raise ValueError("duplicate normalized original ID")
            normalized.add(eid)
            if not re.fullmatch(r"E[1-9][0-9]*", eid) or eid not in admitted:
                raise ValueError("unknown or unavailable original ID")
            selected.append(admitted[eid])
        eligible = selected
    scope = (
        {
            "archive_ref": active["archive_sha256"],
            "round": active["round"],
            "cut_tick": active["cut_tick"],
        }
        if active is not None
        else "retrospective_match"
    )
    binding = digest(
        {
            "archive": archive["archive_sha256"],
            "active": scope,
            "arguments": {k: v for k, v in arguments.items() if k != "cursor"},
        }
    )
    offset = 0
    if arguments["cursor"] is not None:
        try:
            cursor = json.loads(
                base64.urlsafe_b64decode(arguments["cursor"].encode("ascii"))
            )
            if (
                not isinstance(cursor, dict)
                or set(cursor) != {"version", "binding", "offset"}
                or type(cursor["version"]) is not int
                or cursor["version"] != 3
                or cursor["binding"] != binding
                or type(cursor["offset"]) is not int
                or not 0 <= cursor["offset"] < len(eligible)
            ):
                raise ValueError("foreign cursor")
            offset = cursor["offset"]
        except (ValueError, TypeError, UnicodeError, AttributeError) as error:
            raise ValueError("invalid lookup cursor") from error
    historical = active is not None and number < active["round"]
    prefix = f"H{number}:" if historical else ""
    reverse = {
        native: short
        for short, native in archive["wire_bindings"]["reference_aliases"].items()
    }

    def page(items):
        end = offset + len(items)
        more = end < len(eligible)
        token = (
            base64.urlsafe_b64encode(
                canonical({"version": 3, "binding": binding, "offset": end})
            ).decode("ascii")
            if more
            else None
        )
        records = []
        for i, row in items:
            record = _rewrite_references(row, lambda ref: reverse[ref])
            record["evidence_id"] = f"{prefix}E{i + 1}"
            records.append(record)
        return {
            "schema_id": "stratai.coach_evidence_page@1",
            "mode": "records",
            "round": number,
            "archive_ref": archive["archive_sha256"],
            "cut_tick": archive["cut_tick"],
            "participant_ref": archive["participant_ref"],
            "target_label": archive["target_label"],
            "person_bindings": deepcopy(archive["person_bindings"]),
            "tick_rate": packet["tick_rate"],
            "source_policies": deepcopy(packet["source_policies"]),
            "map_reference": deepcopy(packet["map_reference"]),
            "reference_scope": f"{archive['source_alias']}:r{number}",
            "coverage": "requested_filter_only",
            "exposure_status": "prepared_not_confirmed",
            "human_perception_confirmed": False,
            "summary_omissions_do_not_remove_player_knowledge": True,
            "total_for_filter": len(eligible),
            "more": more,
            "next_cursor": token,
            "record_offset": offset,
            "records": records,
            "prepared_evidence_ids": [r["evidence_id"] for r in records],
            "originals_prepared": bool(records),
            "applied_filter": deepcopy(
                {
                    key: arguments[key]
                    for key in (
                        "evidence_ids",
                        "kinds",
                        "accesses",
                        "from_tick",
                        "before_tick",
                    )
                }
            ),
            "pending_evidence_ids": [f"{prefix}E{i + 1}" for i, _ in eligible[end:]]
            if ids
            else [],
            "status": "partial" if more else "complete",
            "deferred_reason": None,
            "required_page_bytes": None,
            "metadata_omitted": False,
        }

    selected = eligible[offset : offset + arguments["limit"]]
    result = page(selected)
    while selected and len(canonical(result)) > max_bytes:
        selected.pop()
        result = page(selected)
    if selected or not eligible[offset:] and len(canonical(result)) <= max_bytes:
        return result

    # A complete original (or even its context metadata) does not fit. Do not
    # advance the cursor or fake exposure. A small protocol reply remains
    # actionable within a multi-query allocation; no original loses metadata.
    metadata_too_large = len(canonical(result)) > max_bytes
    required = len(canonical(page(eligible[offset : offset + 1])))
    result.update(
        status="deferred",
        required_page_bytes=required,
        deferred_reason="metadata_exceeds_page_budget"
        if metadata_too_large
        else "original_exceeds_page_budget",
    )
    if len(canonical(result)) > max_bytes:
        keep = {
            "schema_id",
            "mode",
            "round",
            "archive_ref",
            "cut_tick",
            "participant_ref",
            "coverage",
            "exposure_status",
            "total_for_filter",
            "more",
            "next_cursor",
            "record_offset",
            "records",
            "prepared_evidence_ids",
            "originals_prepared",
            "pending_evidence_ids",
            "status",
            "deferred_reason",
            "required_page_bytes",
        }
        result = {key: value for key, value in result.items() if key in keep}
        result["metadata_omitted"] = True
    if len(canonical(result)) > max_bytes:
        raise ValueError("recovery envelope cannot fit byte budget")
    return result


def batch_lookup(load, active, arguments, *, max_bytes=BATCH_MAX_BYTES):
    """Preserve all queries and pages in order, sharing a fixed response budget.

    Each page retains its own archive and prepared_evidence_ids. The caller must
    confirm delivery separately; there is no aggregate exposure claim here.
    """
    if not isinstance(arguments, dict) or set(arguments) != {"queries"}:
        raise ValueError("batch requires only queries")
    queries = arguments["queries"]
    if not isinstance(queries, list) or not 1 <= len(queries) <= MAX_BATCH_QUERIES:
        raise ValueError("batch requires one to four original-record queries")
    for query in queries:
        _validate_query(query)
    if (
        type(max_bytes) is not int
        or not MIN_BATCH_BYTES <= max_bytes <= BATCH_MAX_BYTES
    ):
        raise ValueError("batch byte budget must be between 8192 and 32768")
    result = {
        "schema_id": "stratai.coach_evidence_batch@1",
        "query_count": len(queries),
        "filter_semantics": FILTER_SEMANTICS,
        "filter_catalog": {
            "kinds": sorted(RECORD_KINDS),
            "accesses": sorted(ADMITTED_ACCESS),
        },
        "pages": [],
    }
    # Account for the envelope and every comma before allocating page budgets.
    remaining = max_bytes - len(canonical(result)) - (len(queries) - 1)
    for index, query in enumerate(queries):
        page_budget = min(32768, remaining // (len(queries) - index))
        if page_budget < 1:
            raise ValueError("batch response cannot fit byte budget")
        page = lookup(load, active, query, max_bytes=page_budget)
        result["pages"].append(page)
        remaining -= len(canonical(page))
    if len(canonical(result)) > max_bytes:
        raise ValueError("complete batch exceeds byte budget")
    return result
