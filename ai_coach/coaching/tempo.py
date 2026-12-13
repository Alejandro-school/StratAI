"""Compact, recipient-specific facts for a single tempo decision in Mirage."""
from collections import Counter
from functools import lru_cache
from math import dist

from ai_coach.interpretation.place_volumes import load_reference, resolve
from ai_coach.interpretation.replay_player_evidence import ADMITTED_ACCESS, CONDITIONAL


@lru_cache(maxsize=8192)
def _place(x, y, z):
    return resolve(dict(x=x, y=y, z=z), load_reference(), map_name="de_mirage")


def _position(record):
    if not all(isinstance(record.get(k), (int, float)) for k in ("x", "y")):
        return {}
    result = {"xy": [round(record["x"], 1), round(record["y"], 1)]}
    place = record.get("place")
    if isinstance(record.get("z"), (int, float)):
        result["z"] = round(record["z"], 1)
        if place is None:
            place = _place(record["x"], record["y"], record["z"])
    if place:
        if place.get("zone"):
            result["zona"] = place["zone"]
        elif place.get("candidates"):
            result["zonas_posibles"] = sorted({v["label"] for v in place["candidates"]})
    return result


def _fields(record, names):
    return {k: record[k] for k in names.split() if record.get(k) is not None}


def tempo_context(packet):
    """Consume only the individual lens built from a fresh, live judgment cut.

    Never copy the collective bindings, raw frame, retrospective candidate prose
    or end-of-round descriptor into the model payload.
    """
    target, side, cut = packet["target_label"], packet["side"], packet["cut_tick"]
    if (packet["purpose"] != "judgment" or packet["target_life"]["can_act"] is not True
            or side not in {"CT", "T"} or packet["map_reference"] != {"pos_x": -3230, "pos_y": 1713, "scale": 5}):
        raise ValueError("live Mirage judgment perspective required")
    people = {r["label"]: r["team"] for r in packet["participants"]}
    if len(people) != len(packet["participants"]) or any(team not in {"T", "CT"} for team in people.values()):
        raise ValueError("unique round roster with known sides required")
    if people.get(target) != side:
        raise ValueError("actor side differs")
    latest, contacts, public, actions, own_track, starts = {}, {}, {}, [], {}, {}
    zone_changes = {}
    sources, groups = {}, Counter()
    kill_refs = []
    floor = cut - 10 * packet["tick_rate"]
    for index, row in sorted(enumerate(packet["records"], 1), key=lambda entry: (
            entry[1]["availability_tick"], entry[1]["observation_tick"])):
        k, access, r = row["kind"], row["access"], row["record"]
        obs, avail = row["observation_tick"], row["availability_tick"]
        if (row["recipient_id"] != target or access not in ADMITTED_ACCESS
                or not 0 <= obs <= avail <= cut or (access in CONDITIONAL and not row["condition"])):
            raise ValueError("row outside recipient, access or causal cut")
        ref = f"E{index}"
        sources[ref] = row["evidence_id"]
        stamp = {"ref": ref, "obs": obs, "disp": avail, "acceso": access}
        groups[k] += 1
        if k == "player_state":
            who = r["steam_id"]
            if people.get(who) != side or r.get("team") != side:
                continue  # Contacts come from their dated observer, never a rival snapshot.
            if access != ("self_state" if who == target else "team_context_conditional"):
                continue
            detail = _fields(r, "alive health weapon has_c4 armor has_helmet weapons money")
            position = {**stamp, **_position(r)}
            if who == target:
                detail.update(_fields(r, "yaw pitch"))
                if floor <= obs and r.get("alive") is True and "xy" in position:
                    if obs in own_track and own_track[obs][:2] != (r["x"], r["y"]):
                        raise ValueError("conflicting own positions at one observation tick")
                    own_track[obs] = (r["x"], r["y"], position)
            latest[who] = {**position, **detail}
            if floor <= obs and r.get("alive") and who not in starts:
                starts[who] = position
            if floor <= obs and r.get("alive"):
                changes = zone_changes.setdefault(who, [])
                zone = latest[who].get("zona") or latest[who].get("zonas_posibles")
                if not changes or zone != changes[-1]["zona"]:
                    changes.append({"obs": obs, "disp": avail, "ref": ref, "zona": zone, "acceso": access})
        elif k == "clock_display" and access == "public_clock":
            latest["reloj"] = {**stamp, "segundos": round(r["time_remaining"])}
        elif k == "round_context" and access == "public_or_objective_proxy":
            latest["fase"] = {**stamp, **_fields(r, "phase decision_status clock_status")}
        elif k == "bomb" and access == "public_or_objective_proxy":
            bomb = {**stamp, **_fields(r, "state position_status site plant_tick position_reason")}
            teammate = r.get("defuser_id")
            if side == "CT" and (r.get("carrier_id") or r.get("state") in {"carried", "dropped", "planting"}):
                raise ValueError("hidden attacking objective in defending perspective")
            if side == "CT" and r.get("position_status") == "observed" and people.get(teammate) != side:
                raise ValueError("objective location lacks a defending-side source")
            if side == "T" and r.get("state") == "defusing":
                raise ValueError("hidden defending objective in attacking perspective")
            if side == "CT" and teammate and teammate != target:
                bomb["acceso"] = "team_context_conditional"
            if r.get("position_status") == "observed" and r.get("position_tick") == obs:
                bomb.update(_position(r))
            if side == "T" and r.get("carrier_id") in people and people[r["carrier_id"]] == side:
                bomb["portador"] = r["carrier_id"]
            latest["C4"] = bomb
        elif k == "event" and access == "public_killfeed" and r.get("type") == "kill":
            public[r["victim_id"]] = {**stamp, **_fields(r, "victim_id killer_id weapon")}
            kill_refs.append(ref)
        elif k in {"sound_information_observation", "information_observation", "utility_information_observation"}:
            observer = r["observer_id"]
            if people.get(observer) != side or access != ("individual_proxy" if observer == target else "communication_conditional"):
                raise ValueError("inconsistent observer route")
            detail = _fields(r, "kind status subject_id subject_side utility_type type_status affiliation object_id")
            if k == "sound_information_observation":
                loc = r.get("emitter_location") or {}
                detail.update(_fields(r, "source_side side_status"))
                if loc.get("status") == "located":
                    detail.update(_fields(loc, "contact_id"), **_position(loc.get("position", {})))
                else:
                    detail["regiones_posibles"] = [v["label"] for v in r.get("region", {}).get("candidates", [])]
            else:
                detail.update(_position(r.get("position", {})))
            identity = (detail.get("contact_id") or detail.get("subject_id") or detail.get("object_id")
                        or tuple(detail.get("regiones_posibles", [])))
            key = (k, observer, identity, detail.get("kind"), detail.get("source_side"))
            old = contacts.get(key)
            signal = {**stamp, "clase": k, "observador": observer, "muestras": 1, **detail}
            if old:
                signal["primera"] = old.get("primera") or {key: value for key, value in old.items()
                                                         if key not in {"clase", "observador", "muestras"}}
                signal["muestras"] = old["muestras"] + 1
            contacts[key] = signal
        elif k in {"projectiles", "active_effects"} and access == "own_utility_tracking" and r.get("thrower_id") == target:
            identity = (k, r.get("projectile_id", r.get("id")))
            contacts[identity] = {**stamp, "clase": k, **_fields(r, "type radius start_tick"), **_position(r)}
        elif k in {"event", "shots", "self_damage", "death_context"}:
            info = _fields(r, "type actor_id player_id victim_id killer_id weapon utility_type damage health")
            witnesses = r.get("observations") or ([r["observation"]] if r.get("observation") else [])
            info["observadores"] = sorted({w["observer_id"] for w in witnesses
                                           if people.get(w.get("observer_id")) == side and w.get("tick", obs) <= avail})
            if k == "death_context" and access == "team_context_conditional":
                info.update(_position(r))
            actions.append({**stamp, "clase": k, **info})
    actor = latest.get(target)
    if not actor or actor["obs"] != cut or actor.get("alive") is not True or target in public:
        raise ValueError("live own frame at the requested cut required")
    if latest.get("fase", {}).get("decision_status") == "round_closed":
        raise ValueError("decision after round closure")
    track = sorted(own_track.items())
    if not track or track[-1][0] != cut:
        raise ValueError("own coordinates missing at cut")
    path = sum(dist(a[:2], b[:2]) for (_, a), (_, b) in zip(track, track[1:]))
    sample_refs = [point[2]["ref"] for _, point in track]
    movement = {"desde": track[0][0], "hasta": cut, "muestras": len(track), "inicio": track[0][1][2],
                "mayor_hueco_ticks": max((b[0]-a[0] for a,b in zip(track, track[1:])), default=0),
                "refs_extremos": [sample_refs[0], sample_refs[-1]],
                "recorrido_xy_muestreado": round(path, 2), "desplazamiento_xy": round(dist(track[0][1][:2], track[-1][1][:2]), 2)}
    bindings = {"fuentes": sources, "registros_por_clase": dict(groups), "muestras_del_recorrido": sample_refs}
    # Atomic E identifiers keep their original meaning. Aggregate E identifiers
    # resolve to local ingredients, including atomic rows omitted from the prompt.
    raw_count = len(packet["records"])
    if len(track) > 1:
        movement_ref = f"E{raw_count + 1}"
        movement.update(ref=movement_ref, obs=cut, disp=cut, acceso="self_state")
        sources[movement_ref] = "#/muestras_del_recorrido"
    scoreboard = None
    counts = packet["alive_counts"]
    if counts["status"] == "derived_from_attested_complete_public_death_ledger":
        derived = {s: sum(team == s and who not in public for who, team in people.items()) for s in ("T", "CT")}
        if any(v not in people for v in public) or derived != counts["counts"]:
            raise ValueError("public deaths and roster disagree")
        score_ref = f"E{raw_count + 2}"
        scoreboard = {"ref": score_ref, "obs": cut, "disp": cut, "acceso": "public_killfeed", "vivos": derived}
        sources[score_ref] = "#/base_vivos_publicos"
        bindings["base_vivos_publicos"] = {"plantilla": people, "bajas": kill_refs}
    else:
        derived = None
    bomb = latest.get("C4")
    clock = latest.get("reloj")
    if clock:
        plant = any(a.get("type") == "bomb_plant" and a["disp"] <= clock["obs"] for a in actions)
        clock["tipo"] = "estimación tras plantado público" if plant else "tiempo de ronda aproximado"
    if bomb and bomb["obs"] == cut and "xy" in bomb:
        bomb["distancia_xy_aprox"] = round(dist(actor["xy"], bomb["xy"]))
    context = {"mapa": "Mirage", "ronda": packet["round"], "jugador": target, "bando": side, "tick": cut,
               "hz": packet["tick_rate"], "estado_propio": actor, "movimiento": movement, "reloj": latest.get("reloj"),
               "fase": latest.get("fase"), "C4": bomb, "vivos_publicos": derived, "bajas_publicas": list(public.values()),
               "marcador_publico": scoreboard,
               "zonas_recorridas": zone_changes,
               "aliados": {who: {**latest[who], "inicio_ventana": starts.get(who)} for who in people if who in latest and who != target and who not in public
                           and latest[who].get("alive")}, "senales": list(contacts.values()), "acciones": actions}
    return context, bindings
