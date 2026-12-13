"""Independent factual sweep regressions; no API and no tactical oracle.

Sources pass through the maintained individual producer and archive admission.
Receiving selected originals is deliberately not called exhaustive game review.
"""
from collections import Counter
from copy import deepcopy
import pytest

from ai_coach.interpretation.replay_player_evidence import build_player_evidence
from ai_coach.interpretation.replay_player_match import archive_round
from ai_coach.interpretation.replay_player_transport import canonical, _rewrite_references
from ai_coach.tests.test_replay_player_evidence import source, ROSTER


def _date(value, tick):
    if isinstance(value, dict):
        return {key: tick if key in ("tick", "observation_tick", "availability_tick")
                else _date(item, tick) for key, item in value.items()}
    if isinstance(value, list):
        return [_date(item, tick) for item in value]
    return value


def _archive(*, number=1, side="T", frames=None, events=None, information=None,
             sound=None, end=1400):
    """Three cells, sparse/dense variants, and a non-development protagonist M9."""
    data = source()
    roster = deepcopy(ROSTER)
    if side == "CT":
        for person in roster:
            person["team"] = "CT" if person["team"] == "T" else "T"
        for player in data["frame"]["players"]:
            player["team"] = "CT"
    data["frame"]["projectiles"][0]["thrower_id"] = "9"
    ticks = frames if frames is not None else [100, 200, 300, 739, 740, 741, 1380, end]
    history = [_date(data["frame"], tick) for tick in ticks]
    data.update(round=number, side=side, tick=end, availability_tick=end,
                frame=deepcopy(history[-1]), frames=history, events=events or [])
    data["information"]["observations"] = information or []
    data["sound_information"]["observations"] = sound or []
    active = build_player_evidence(data, roster, target_player_id="9",
                                  source_alias="sweep-adversarial", purpose="discovery",
                                  public_deaths_complete=True)
    descriptor = {"round": number, "start_tick": 100, "end_tick": end,
                  "side": side, "roster": roster, "target_label": side + "3"}
    return archive_round(active, descriptor, target_id="9", source_sha256="d" * 64)


def _shot(tick, identity, *, extra=""):
    return {"id": identity, "type": "weapon_fire", "actor_id": "9",
            "actor_team": "T", "tick": tick, "availability_tick": tick,
            "source": {"kind": "demo_atomic_event"}, "annotation": extra}


def _observation(tick, identity, *, observer="9", recipient_tick=None):
    available = tick if recipient_tick is None else recipient_tick
    return {"id": identity, "observer_id": observer, "subject_id": "2",
            "observation_tick": tick, "availability_tick": tick,
            "position": {"x": tick, "y": 9}, "status": "estimated",
            "recipients": [{"player_id": "9", "availability_tick": available,
                            "reception": "origin" if observer == "9" else "possible"}]}


class _Store:
    source_alias = "sweep-adversarial"
    participant_ref = "M9"

    def __init__(self, archives):
        self.archives = {archive["round"]: archive for archive in archives}
        self.round_numbers = tuple(self.archives)

    def load(self, number):
        return self.archives[number]


def _originals(archive):
    refs = {native: alias for alias, native in archive["wire_bindings"]["reference_aliases"].items()}
    result = {}
    for index, native in enumerate(archive["context"]["model_input"]["records"]):
        row = _rewrite_references(native, refs.__getitem__)
        row["evidence_id"] = f"E{index + 1}"
        result[row["evidence_id"]] = row
    return result


def _rows(survey):
    return [row for unit in survey["units"] for row in unit["records"]]


def test_sweep_visits_empty_cells_and_retains_all_original_actions_on_both_sides_of_boundary():
    from ai_coach.coaching.survey import build_survey

    archive = _archive(frames=[100, 1400],
                       events=[_shot(tick, f"shot-{tick}") for tick in (739, 740, 1380, 1400)])
    before = canonical(archive)
    survey = build_survey(archive)
    assert [(unit["from_tick"], unit["before_tick"]) for unit in survey["units"]] == [
        (100, 740), (740, 1380), (1380, 1401)]
    expected = _originals(archive)
    mandatory = {eid for eid, row in expected.items() if row["access"] == "self_action"}
    assert len(mandatory) == 4
    selected = _rows(survey)
    assert mandatory <= {row["evidence_id"] for row in selected}
    for unit in survey["units"]:
        assert all(unit["from_tick"] <= row["availability_tick"] < unit["before_tick"]
                   for row in unit["records"])
        assert unit["prepared_evidence_ids"] == [row["evidence_id"] for row in unit["records"]]
    assert all(row == expected[row["evidence_id"]] for row in selected)
    assert canonical(archive) == before

    empty = build_survey(_archive(frames=[100, 1400]))["units"][1]
    assert empty["status"] == "empty" and empty["records"] == []
    assert empty["coverage"]["available_records"] == empty["coverage"]["pending_records"] == 0


def test_dense_states_cannot_evict_distinct_duplicate_actions_or_self_damage():
    from ai_coach.coaching.survey import build_survey

    events = [_shot(200, "duplicate-a"), _shot(200, "duplicate-b"),
              {"id": "hurt", "type": "player_hurt", "tick": 201,
               "availability_tick": 201, "victim_id": "9", "damage": 23, "health": 77}]
    archive = _archive(frames=list(range(100, 740)) + [740, 1400], events=events)
    survey = build_survey(archive)
    expected = _originals(archive)
    mandatory = {eid for eid, row in expected.items()
                 if row["access"] == "self_action" or row["kind"] == "self_damage"}
    assert len(mandatory) == 3
    chosen = [row["evidence_id"] for row in _rows(survey)]
    assert mandatory <= set(chosen)
    assert all(chosen.count(eid) == 1 for eid in mandatory)
    first = survey["units"][0]
    coverage = first["coverage"]
    assert coverage["available_records"] == coverage["selected_records"] + coverage["pending_records"]
    assert coverage["families"]["own_state"]["pending"] > 0
    assert first["status"] == "partial"


def test_individual_and_conditional_contacts_keep_distinct_origins_and_late_receipt():
    from ai_coach.coaching.survey import build_survey

    archive = _archive(information=[_observation(200, "own-first"),
                                   _observation(201, "own-last"),
                                   _observation(202, "teammate", observer="7", recipient_tick=740)],
                       sound=[{**_observation(203, "heard"),
                               "emitter_location": {"actor_id": "2", "x": 40, "y": 50}}])
    survey = build_survey(archive)
    expected = _originals(archive)
    originals = {eid for eid, row in expected.items() if row["kind"].endswith("_observation")}
    chosen = {row["evidence_id"]: row for row in _rows(survey)}
    assert len(originals) == 4 and originals <= chosen.keys()
    assert all(chosen[eid] == expected[eid] for eid in originals)
    conditional = next(row for row in chosen.values() if row["access"] == "communication_conditional")
    assert conditional["availability_tick"] == 740 and conditional["condition"]
    assert conditional not in survey["units"][0]["records"]
    assert conditional in survey["units"][1]["records"]
    assert any(row["access"] == "own_utility_tracking" for row in chosen.values())


def test_batch_partition_changes_neither_units_nor_record_identity_across_side_switch():
    from ai_coach.coaching.survey import build_survey_plan

    store = _Store([_archive(number=2), _archive(number=13, side="CT")])
    one = build_survey_plan(store, max_rounds_per_batch=1)
    two = build_survey_plan(store, max_rounds_per_batch=4)
    assert one["status"] == two["status"] == "prepared"
    assert one["unit_ids"] == two["unit_ids"] and len(one["unit_ids"]) == 6

    def flatten(plan):
        facts = Counter()
        for batch in plan["batches"]:
            assert batch["payload_bytes"] == len(canonical(batch["payload"])) <= plan["max_batch_bytes"]
            assert batch["units"] == batch["payload"]["units"]
            for unit in batch["units"]:
                archive = store.load(unit["round"])
                expected = _originals(archive)
                for row in unit["records"]:
                    assert row == expected[row["evidence_id"]]
                    assert batch["prepared_exposure"][(unit["round"], row["evidence_id"])] == archive["archive_sha256"]
                    facts[(unit["round"], row["evidence_id"], canonical(row))] += 1
        return facts
    assert flatten(one) == flatten(two)
    metadata = {meta["round"]: meta for batch in two["batches"]
                for meta in batch["payload"]["round_metadata"]}
    assert metadata[2]["person_bindings"]["T3"] == metadata[13]["person_bindings"]["CT3"] == "M9"


def test_oversized_mandatory_action_blocks_instead_of_claiming_delivery_or_trimming():
    from ai_coach.coaching.survey import build_survey_plan

    archive = _archive(events=[_shot(200, "large-original", extra="x" * 600000)])
    plan = build_survey_plan(_Store([archive]))
    assert plan["status"] == "blocked" and plan["blocked_units"]
    original = next(row for row in _originals(archive).values() if row["access"] == "self_action")
    assert len(canonical(original)) > plan["max_batch_bytes"]
    exposed = {key for batch in plan["batches"] for key in batch["prepared_exposure"]}
    assert (1, original["evidence_id"]) not in exposed
    assert any(unit["unit_id"] == "r1:100:740" for unit in plan["blocked_units"])


def test_transport_split_preserves_every_selected_original_and_has_no_missing_parts():
    from ai_coach.coaching.survey import build_survey_plan

    archive = _archive(frames=[100, 1400], events=[
        _shot(200 + i, f"distinct-{i}", extra="native-value-" * 10) for i in range(80)])
    store = _Store([archive])
    wide = build_survey_plan(store)
    narrow = build_survey_plan(store, max_batch_bytes=16384)
    assert wide["status"] == narrow["status"] == "prepared"
    expected = Counter((unit["unit_id"], canonical(row)) for batch in wide["batches"]
                       for unit in batch["units"] for row in unit["records"])
    actual = Counter((unit["unit_id"], canonical(row)) for batch in narrow["batches"]
                     for unit in batch["units"] for row in unit["records"])
    assert actual == expected
    parts = [unit for batch in narrow["batches"] for unit in batch["units"]
             if unit["unit_id"] == "r1:100:740"]
    assert len(parts) > 1
    assert [unit["part_index"] for unit in parts] == list(range(1, len(parts) + 1))
    assert all(unit["part_count"] == len(parts) for unit in parts)
    assert len({unit["unit_key"] for unit in parts}) == len(parts)
    assert all(len(canonical(batch["payload"])) <= 16384 for batch in narrow["batches"])


def test_interrupted_sweep_retains_only_previously_confirmed_originals(tmp_path):
    from ai_coach.coaching import flow
    from ai_coach.coaching.contracts import strict_json
    from ai_coach.tests.test_coaching_flow import Fake, SweepStore, output, screening_response, model_payload

    store = SweepStore()

    class Interrupted(Fake):
        generations = 0

        def post(self, path, request):
            if path == "/responses/input_tokens":
                return super().post(path, request)
            self.posts.append((path, deepcopy(request)))
            self.generations += 1
            if self.generations == 2:
                raise OSError("simulated transport interruption")
            payload = model_payload(request)
            return output(screening_response(payload["units"]))

    fake = Interrupted([])
    result = flow.run_match(store, {"round_numbers": list(store.round_numbers)},
                            tmp_path / "interrupted", lambda _: fake, lambda: None)
    assert result["status"] == "stopped" and result["failure_class"] == "OSError", result
    assert fake.generations == 2 and fake.closed
    assert result["rounds_with_originals"] == 4
    assert result["rounds_index_only"] == list(range(5, 21))
    assert len(result["confirmed_units"]) == 4 and len(result["pending_units"]) == 16
    assert result["priorities"] == [] and result["screening_complete"] is False
    second = strict_json((tmp_path / "interrupted/screening/S02/stage-receipt.json").read_bytes())
    assert second["prepared_exposure"] and second["attempted_exposure"]
    assert second["exposure"] == []


@pytest.mark.parametrize("failure", ["schema", "parse"])
def test_received_originals_survive_rejected_model_output_without_validated_units(tmp_path, failure):
    from ai_coach.coaching import flow
    from ai_coach.coaching.contracts import strict_json
    from ai_coach.tests.test_coaching_flow import Fake, SweepStore, output

    store = SweepStore()
    response = output({"unexpected": "not a screening result"})
    if failure == "parse":
        response["output"][0]["content"][0]["text"] = "{invalid JSON"
    fake = Fake([response])
    result = flow.run_match(store, {"round_numbers": list(store.round_numbers)},
                            tmp_path / "rejected", lambda _: fake, lambda: None)
    receipt = strict_json((tmp_path / "rejected/screening/S01/stage-receipt.json").read_bytes())
    assert receipt["status"] == "stopped" and receipt["exposure"]
    assert receipt["exposure"] == receipt["prepared_exposure"]
    assert result["status"] == "stopped", result
    assert result["failure_class"] == ("ValueError" if failure == "schema" else "JSONDecodeError")
    assert result["rounds_with_originals"] == 4
    assert result["rounds_index_only"] == list(range(5, 21))
    assert result["confirmed_units"] == [] and len(result["pending_units"]) == 20
    assert result["priorities"] == [] and result["screening_complete"] is False
    assert result["generation_attempts"] == 1 and fake.closed


def test_complete_survey_over_eight_batches_stops_before_any_count_or_client(tmp_path, monkeypatch):
    from ai_coach.coaching import flow, survey_flow
    from ai_coach.coaching.contracts import strict_json
    from ai_coach.coaching.survey import build_survey_plan
    from ai_coach.tests.test_coaching_flow import SweepStore

    store = SweepStore()
    plan = build_survey_plan(store, max_rounds_per_batch=1)
    assert len(plan["batches"]) == 20 and plan["status"] == "prepared"
    monkeypatch.setattr(survey_flow, 'build_survey_plan', lambda supplied: plan)
    constructed = []

    def factory(path):
        constructed.append(path)
        pytest.fail('over-budget complete plan must stop before client')

    result = flow.run_match(store, {"round_numbers": list(store.round_numbers)},
                            tmp_path / 'too-many-batches', factory, lambda: None)
    assert result["status"] == "incomplete", result
    assert result["planned_batches"] == 20
    assert result["prepared_originals"] > 0
    assert result["rounds_with_originals"] == 0 and result["rounds_index_only"] == list(range(1, 21))
    assert result["count_attempts"] == result["generation_attempts"] == 0 and constructed == []
    assert len(result["pending_units"]) == 20 and result["confirmed_units"] == []
    reading = strict_json((tmp_path / 'too-many-batches/screening-review.json').read_bytes())
    assert reading == {'dispositions': [], 'candidates': [], 'exposure': []}
