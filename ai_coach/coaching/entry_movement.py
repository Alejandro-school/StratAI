"""Opt-in Mirage search for assisted reviews. Movement only opens a candidate."""
from collections import defaultdict, deque
from dataclasses import dataclass, replace
from math import isfinite

from ai_coach.interpretation.replay_player_match import check_archive
from .entry_support import Advance, Evidence

# Calibrated to the development radar and its four-tick samples only.
MIRAGE_REFERENCE = "a0b0d249fe7fafcbfdf4f51b14dcc1ca6859441e34a6c2bb4a6b6fdbd06602f7"
_SITES = {"BombsiteA": "A", "BombsiteB": "B"}
# Destination, route, horizontal axis, sign towards the site.
_LANES = {
    "TRamp": ("A", "rampa", 0, -1),
    "PalaceInterior": ("A", "palacio", 0, -1),
    "position.palace0": ("A", "palacio", 0, -1),
    "Scaffolding": ("A", "salida A", 0, -1),
    "Connector": ("A", "conector", 1, -1),
    "Stairs": ("A", "conector", 1, -1),
    "Jungle": ("A", "jungla", 0, 1),
    "Apartments": ("B", "apartamentos", 1, -1),
    "position.alleyac": ("B", "apartamentos", 0, -1),
    "Ladder": ("B", "corta", 0, -1),
    "position.ladder0": ("B", "corta", 0, -1),
    "position.tunnel0": ("B", "corta", 0, -1),
    "Truck": ("B", "salida B", 1, -1),
    "Shop": ("B", "mercado", 1, 1),
    "position.shop0": ("B", "mercado", 1, 1),
    "position.shop1": ("B", "mercado", 1, 1),
}
_APPROACHES = {
    "rampa": {"PalaceAlley", "position.palacealley0"},
    "palacio": {"PalaceAlley", "position.palacealley0"},
    "conector": {"Middle", "position.sniper0", "Underpass", "SnipersNest", "Jungle"},
    "jungla": {"Connector", "SnipersNest", "Stairs"},
    "apartamentos": {"BackAlley", "House"},
    "corta": {"Catwalk", "position.sniper0", "Middle"},
    "mercado": {"CTSpawn"},
}


@dataclass(frozen=True)
class _Sample:
    evidence: Evidence
    xy: tuple[float, float]
    volume: str | None

    @property
    def area(self):
        return self.volume or self.evidence.area


def _dated(row, tick):
    return bool(row) and 0 <= row.get("observation_tick", -1) <= row.get("availability_tick", -1) <= tick


def _site(area):
    return _SITES.get(area) or (_LANES[area][0] if area in _LANES else None)


def _sample(row, eid, tick):
    p = row["record"]
    if not (p.get("alive") is True and p.get("knowledge") == "own_team_snapshot"
            and p.get("team") == "T" and _dated(row, tick) and row["observation_tick"] == tick):
        return None
    if not all(type(p.get(k)) in (int, float) and isfinite(p[k]) for k in ("x", "y", "z")):
        return None
    evidence = Evidence.from_row(row, eid)
    place = p.get("place")
    volume = None
    if (_dated(place, tick) and place["observation_tick"] == tick
            and place.get("status") == "mapped" and place.get("reference_id") == MIRAGE_REFERENCE):
        volume = place.get("zone")
        if _site(volume) and _site(evidence.area) and _site(volume) != _site(evidence.area):
            return None
    return _Sample(evidence, (p["x"], p["y"]), volume)


def _history(packet):
    target = packet["target_label"]
    samples = defaultdict(dict)
    for i, row in enumerate(packet["records"], 1):
        if row["kind"] != "player_state" or row["recipient_id"] != target:
            continue
        actor = row["record"].get("steam_id")
        access = "self_state" if actor == target else "team_context_conditional"
        if not actor or row["access"] != access or row["record"].get("team") != "T":
            continue
        tick = row["observation_tick"]
        # The current HUD can repeat a historical timestamp with a later death.
        # Keep the original frame and apply that death at its own availability.
        if actor not in samples[tick]:
            samples[tick][actor] = _sample(row, f"E{i}", tick)
    return samples


def _events(view):
    deaths = defaultdict(set)
    objective = defaultdict(set)
    for row in (*view.get("deaths", ()), *view["frame"].get("death_markers", ())):
        tick = row.get("availability_tick", row.get("tick", -1))
        if row.get("victim_id") and 0 <= row.get("tick", -1) <= tick <= view["tick"]:
            deaths[tick].add(row["victim_id"])
    for row in view.get("events", ()):
        tick = row.get("availability_tick", row.get("tick", -1))
        if not 0 <= row.get("tick", -1) <= tick <= view["tick"]:
            continue
        kind = row.get("type")
        if row.get("victim_id") and kind == "kill" and row.get("knowledge") == "public_killfeed":
            deaths[tick].add(row["victim_id"])
        if kind in {"bomb_plant_start", "bomb_plant", "bomb_plant_abort"} and row.get("knowledge") in {
            "own_team_objective_event", "public_objective_event", "public_bomb_event"
        }:
            objective[tick].add(kind)
    return deaths, objective


def _forward(track, lane):
    if not lane or len(track) != 3 or _LANES.get(track[1].area) != lane:
        return False
    axis, sign = lane[2:]
    a, b, c = (sample.xy[axis] * sign for sample in track)
    return b - a > 1 and c - b > 1


def _compatible(area, site, route):
    return _site(area) == site or area in _APPROACHES.get(route, ())


def detect_advances(discovery):
    """Scan all individual originals, including movement between compact survey boundaries."""
    check_archive(discovery)
    if discovery["context"]["model_input"]["purpose"] != "discovery":
        raise ValueError("advance discovery requires a discovery archive")
    return _scan(discovery)


def _scan(archive):
    """Use only previously validated archives. The end of an interval is exclusive."""
    packet = archive["context"]["model_input"]
    view = archive["context"]["bindings"]["team_context"]["model_input"]["source"]
    if packet["side"] != "T" or packet["tick_rate"] != 64 or view.get("place_reference_id") != MIRAGE_REFERENCE:
        raise ValueError("advance review requires the supported T-side Mirage reference at 64 Hz")
    target = packet["target_label"]
    frames = {f["tick"]: f for f in view["frames"]}
    samples = _history(packet)
    deaths, objective = _events(view)
    down, entered = set(), set()
    groups, live, legs = {}, {}, {}
    tracks = defaultdict(lambda: deque(maxlen=3))
    result = []
    last = None
    planting = False

    def close(actor, tick, reason):
        index = live.pop(actor, None)
        if index is not None:
            result[index] = replace(result[index], before_tick=tick, end_reason=reason)
            legs.pop(actor, None)

    def close_all(tick, reason):
        for actor in list(live):
            close(actor, tick, reason)
        tracks.clear()

    for tick in sorted(set(frames) | deaths.keys() | objective.keys()):
        if last is not None and tick > last + 4:
            close_all(last + 4, "gap")
        down.update(deaths.get(tick, ()))
        if target in down:
            close_all(tick, "own_down")
            break
        for actor in deaths.get(tick, ()):
            close(actor, tick, "ally_down")
        actions = objective.get(tick, ())
        if "bomb_plant" in actions:
            close_all(tick, "planted")
            break
        if actions:
            close_all(tick, "planting")
            planting = "bomb_plant_start" in actions
        if tick not in frames:
            continue
        if last is not None and tick != last + 4:
            close_all(tick, "gap")
        last = tick
        frame = frames[tick]
        phase, bomb = frame.get("round_context"), frame.get("bomb")
        if (_dated(phase, tick) and phase.get("phase") in {"ended", "planted"}
                or _dated(bomb, tick) and (bomb.get("state") in {"planted", "resolved", "exploded", "defused"}
                    or bomb.get("objective_phase") == "resolved" or bomb.get("is_planted_now"))):
            close_all(tick, "round_closed")
            break
        team = {p: s for p, s in samples[tick].items() if s and p not in down}
        if (target not in team or not _dated(phase, tick) or phase.get("phase") != "preplant"
                or phase["observation_tick"] != tick or phase.get("pause_state") != "running"
                or not _dated(bomb, tick) or bomb["observation_tick"] != tick or planting
                or bomb.get("state") not in {"carried", "dropped"}):
            close_all(tick, "unavailable")
            continue
        own = team[target]
        players = {p: s for p, s in team.items() if p != target}
        if own.area in _SITES:
            close_all(tick, "own_inside")
            entered.add(_SITES[own.area])
        occupied = {_site(s.area) for s in players.values()}
        for site in ("A", "B"):
            if site not in occupied:
                groups.pop(site, None)
                entered.discard(site)
        for actor in tracks.keys() - players.keys():
            close(actor, tick, "missing")
            tracks[actor].clear()
        for actor, sample in sorted(players.items()):
            track = tracks[actor]
            track.append(sample)
            lane = _LANES.get(sample.area)
            if actor in live:
                index = live[actor]
                signal = result[index]
                route = signal.routes[-1][1]
                if _SITES.get(sample.area) == signal.site and _compatible(own.area, signal.site, route):
                    if signal.inside_tick is None:
                        result[index] = replace(signal, inside_tick=tick)
                elif signal.inside_tick is not None or not lane or lane[0] != signal.site:
                    close(actor, tick, "left_access")
                else:
                    if route != lane[1]:
                        result[index] = replace(signal, routes=(*signal.routes, (tick, lane[1])))
                    # Preserve the initial family. Crossing into a different
                    # access is not a comparable displacement along this axis.
                    previous, origin = legs[actor]
                    if lane[1] != previous[1]:
                        continue
                    if lane[2:] != previous[2:]:
                        legs[actor] = lane, sample.xy
                    elif (sample.xy[lane[2]] - origin[lane[2]]) * lane[3] < -1:
                        close(actor, tick, "retreated")
            if actor in live or own.area in _SITES or not _forward(track, lane) or lane[0] in entered:
                continue
            site, route = lane[:2]
            live[actor] = len(result)
            legs[actor] = lane, track[0].xy
            result.append(Advance(
                archive_ref=archive["archive_sha256"], target=target, ally=actor, site=site,
                group_start=groups.setdefault(site, tick), trace=tuple(s.evidence for s in track),
                positions=tuple(s.xy for s in track), volumes=tuple(s.volume for s in track),
                own=own.evidence, own_volume=own.volume, routes=((tick, route),), inside_tick=None,
                before_tick=archive["cut_tick"] + 1, end_reason="cut",
            ))
    if last is not None and archive["cut_tick"] >= last + 4:
        close_all(last + 4, "gap")
    return tuple(result)


def match_advance(active, signal, *, require_route):
    """Rebuild the prefix from a checked judgment. Return only its own evidence IDs."""
    tick = active["cut_tick"]
    routes = tuple(step for step in signal.routes if step[0] <= tick)
    inside = signal.inside_tick if signal.inside_tick is not None and signal.inside_tick <= tick else None
    for candidate in _scan(active):
        if not (candidate.includes(tick) and candidate.ally == signal.ally and candidate.target == signal.target
                and candidate.group_start == signal.group_start and candidate.site == signal.site
                and candidate.approach.available == signal.approach.available and candidate.positions == signal.positions
                and candidate.volumes == signal.volumes and candidate.own_volume == signal.own_volume
                and candidate.own.area == signal.own.area
                and [r.area for r in candidate.trace] == [r.area for r in signal.trace]
                and candidate.routes == routes and candidate.inside_tick == inside):
            continue
        if require_route:
            packet = active["context"]["model_input"]
            now = packet["target_life"]["snapshot_tick"]
            own = _history(packet)[now].get(candidate.target)
            if not own or not _compatible(own.area, candidate.site, routes[-1][1]):
                return None
        return candidate
    return None
