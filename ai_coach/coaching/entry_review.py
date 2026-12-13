"""Assisted entry review. The only player-facing text comes from checked templates.

A reviewer supplies the interpretation and viability. Neither proximity nor a
valid citation is a tactical judgment. No free-form model text is published.
"""
from dataclasses import dataclass, replace

from ai_coach.interpretation.replay_player_evidence import _death_ticks
from ai_coach.interpretation.replay_player_match import check_archive, resolve_match_evidence
from .entry_movement import detect_advances, match_advance
from .entry_support import Advance, detect_entries, review_advances, review_entries, summarize_entries
from .survey import _area


@dataclass(frozen=True)
class ReviewedOption:
    reviewer: str
    archive_ref: str
    actor: str
    ally: str
    tick: int
    action: str
    feasible: bool
    comparison: str


@dataclass(frozen=True)
class EntryPremises:
    actor: str
    ally: str
    tick: int
    alive: bool
    health: int
    bomb_state: str
    carrier: str | None
    own_area: str | None
    ally_area: str | None
    choice: str
    option: ReviewedOption | None = None
    support_id: str | None = None


# These describe the disposition of a human review, never a hidden intention.
_READINGS = {
    "supported": ("fulfilled", "La revisión confirma que el titular ya acompañaba la entrada."),
    "same_decision": ("excluded", "La revisión atribuye este cruce a la misma elección de apoyo. No se cuenta dos veces."),
    "no_opportunity": ("excluded", "La revisión descartó una oportunidad real de acompañar."),
    "covered": ("valid_alternative", "Cubrir otra amenaza era igual de defendible según la revisión."),
    "missed": ("failed", "La revisión confirma una opción viable y mejor de acompañar al compañero."),
}
_REASONS = {
    "after_plant": "La aproximación empezó después del plantado.",
    "target_dead": "El titular ya había caído al comenzar la aproximación.",
    "decision_not_reviewed": "Falta revisar si hubo una oportunidad de apoyo.",
    "missing_approach": "Falta la zona anterior al cruce.",
    "missing_target_state": "Falta una muestra simultánea del titular.",
    "plant_order_unknown": "No se puede ordenar la aproximación y el plantado.",
    "approach_order_unknown": "No se puede ordenar la aproximación y el cruce.",
}


class _Unverified(ValueError):
    """Only these fixed explanations may appear in an internal card."""


def _require(ok, message):
    if not ok:
        raise _Unverified(message)


def _last(rows, kind, actor, access, tick):
    candidates = [(i, r) for i, r in enumerate(rows, 1)
                  if r["kind"] == kind and r["access"] == access
                  and (actor is None or r["record"].get("steam_id") == actor)
                  and r["availability_tick"] <= tick]
    _require(candidates, "Falta una muestra necesaria en el corte.")
    index, row = max(candidates, key=lambda pair: (pair[1]["observation_tick"], pair[1]["availability_tick"]))
    return f"E{index}", row


def _check_option(claim, archive):
    option = claim.option
    if claim.choice not in ("missed", "covered"):
        _require(option is None, "La alternativa no corresponde a esta valoración.")
        return None
    _require(isinstance(option, ReviewedOption) and isinstance(option.reviewer, str) and option.reviewer.strip()
             and option.archive_ref == archive["archive_sha256"] and type(option.tick) is int
             and (option.actor, option.ally, option.tick) == (claim.actor, claim.ally, claim.tick)
             and option.action == "accompany" and option.feasible is True
             and option.comparison == ("better" if claim.choice == "missed" else "equal"),
             "Falta confirmar una alternativa viable y su valor en este corte.")
    return "Acompañar la entrada del compañero."


def check_premises(active, claim):
    """Resolve the latest state of each party in the fresh individual archive."""
    check_archive(active)
    packet = active["context"]["model_input"]
    life = packet["target_life"]
    _require(isinstance(claim, EntryPremises) and isinstance(claim.ally, str)
             and isinstance(claim.choice, str) and (claim.carrier is None or isinstance(claim.carrier, str))
             and packet["purpose"] == "judgment" and packet["side"] == "T" and type(claim.tick) is int
             and active["cut_tick"] == claim.tick and active["target_label"] == claim.actor
             and claim.ally != claim.actor and claim.ally in active["person_bindings"],
             "El corte o el destinatario no coincide con la decisión.")
    rows = packet["records"]
    own_id, own = _last(rows, "player_state", claim.actor, "self_state", claim.tick)
    ally_id, ally = _last(rows, "player_state", claim.ally, "team_context_conditional", claim.tick)
    bomb_id, bomb = _last(rows, "bomb", None, "public_or_objective_proxy", claim.tick)
    me, other, objective = (row["record"] for row in (own, ally, bomb))
    _require(life["can_act"] is True and me["alive"] is claim.alive is True
             and type(claim.health) is int and type(me.get("health")) is int
             and me["health"] == claim.health and 0 < claim.health <= 100,
             "La vida del titular no coincide con el estado registrado.")
    _require(me["team"] == other["team"] == "T" and other["alive"] is True
             and type(other.get("health")) is int and 0 < other["health"] <= 100,
             "El compañero debe estar vivo y pertenecer al mismo equipo.")
    for row in (own, ally, bomb):
        _require(row["recipient_id"] == claim.actor and row["observation_tick"] == life["snapshot_tick"]
                 and row["observation_tick"] <= row["availability_tick"] <= claim.tick,
                 "La muestra no pertenece al último estado disponible.")
    _require(claim.bomb_state in ("carried", "dropped", "planting")
             and objective.get("state") == claim.bomb_state and objective.get("carrier_id") == claim.carrier
             and ((claim.carrier is None) if claim.bomb_state == "dropped" else claim.carrier in active["person_bindings"]),
             "El estado o el portador de la C4 no coincide con el corte.")
    matched = [(own_id, own), (ally_id, ally), (bomb_id, bomb)]
    if claim.carrier is not None and claim.carrier not in (claim.actor, claim.ally):
        carrier_id, carrier = _last(rows, "player_state", claim.carrier, "team_context_conditional", claim.tick)
        _require(carrier["record"]["alive"] is True and carrier["record"]["team"] == "T"
                 and type(carrier["record"].get("health")) is int and 0 < carrier["record"]["health"] <= 100
                 and carrier["recipient_id"] == claim.actor and carrier["observation_tick"] == life["snapshot_tick"], "Falta el estado del portador de la C4.")
        matched.append((carrier_id, carrier))
    # A death between frames can leave a live historical sample. Apply the
    # same dated death sources used for the target to the other required players.
    view = active["context"]["bindings"]["team_context"]["model_input"]["source"]
    required_alive = {row["record"]["steam_id"] for _, row in matched if row["kind"] == "player_state"}
    _require(not any(_death_ticks(view, player) for player in required_alive),
             "Ya consta una baja que invalida la decisión.")
    for row in rows:
        if row["observation_tick"] != life["snapshot_tick"] or row["availability_tick"] > claim.tick:
            continue
        state = row["record"]
        if row["kind"] == "player_state" and state.get("team") == "T":
            if state["steam_id"] in required_alive:
                _require(state.get("alive") is True and type(state.get("health")) is int
                         and 0 < state["health"] <= 100,
                         "Los estados de vida se contradicen en este corte.")
            _require(state.get("has_c4") is (state["steam_id"] == claim.carrier),
                     "La C4 y los estados de equipo se contradicen.")
        elif row["kind"] == "bomb":
            _require(state.get("state") == claim.bomb_state and state.get("carrier_id") == claim.carrier,
                     "Hay registros contradictorios de la C4.")
    _require(claim.own_area and claim.ally_area and _area(own) == claim.own_area and _area(ally) == claim.ally_area,
             "Falta una referencia de zona compatible con la decisión.")
    _require(claim.choice in _READINGS, "El criterio de juego no está reconocido.")
    if claim.choice == "same_decision":
        _require(isinstance(claim.support_id, str) and claim.support_id.strip(), "Falta el apoyo relacionado.")
    else:
        _require(claim.support_id is None, "Vínculo de apoyo inesperado.")
    option = _check_option(claim, active)
    ids = [key for key, _ in matched]
    conditions = [key for key, row in matched if row["access"] == "team_context_conditional"]
    resolve_match_evidence(active, None, ids, actor_label=claim.actor, conditional_ids=conditions)
    refs = [_reference(key, row) for key, row in matched]
    carrier_text = ("el compañero de la ficha" if claim.carrier == claim.ally else
                    "el titular" if claim.carrier == claim.actor else "otro compañero")
    bomb_text = "C4 en el suelo." if claim.carrier is None else f"{carrier_text.capitalize()} lleva la C4."
    if claim.bomb_state == "planting":
        bomb_text = f"Plantado en curso por {carrier_text}."
    facts = [f"Titular en {claim.own_area} con {claim.health} de vida.",
             f"Compañero en {claim.ally_area} según el contexto de equipo. Percepción individual sin confirmar.",
             bomb_text]
    return dict(cut_archive=active["archive_sha256"], citations=refs, evidence=facts, alternative=option)


def _reference(key, row):
    return dict(id=key, observed=row["observation_tick"], available=row["availability_tick"],
                access=row["access"], condition=row["condition"])


def _inspect(discovery, card, claim, load_cut):
    item, signal = card.assessment, card.selected
    _require(isinstance(claim, EntryPremises), "Faltan premisas comprobables para este juicio.")
    _require((signal.target, signal.ally, item.cut_tick) == (claim.actor, claim.ally, claim.tick)
             and isinstance(claim.choice, str) and claim.choice in _READINGS and _READINGS[claim.choice][0] == item.status,
             "El juicio no corresponde a este actor, momento o acción.")
    active = load_cut(discovery["round"], item.cut_tick)
    _require(active and all(active.get(k) == discovery[k] for k in (
        "source_alias", "source_sha256", "round", "descriptor", "participant_ref", "target_label", "person_bindings"))
        and active["context"]["model_input"]["tick_rate"] == discovery["context"]["model_input"]["tick_rate"],
        "El corte no corresponde a la fuente y ronda de esta ficha.")
    if claim.option is not None:
        _require(isinstance(claim.option, ReviewedOption) and claim.option.reviewer == item.reviewer,
                 "La valoración de la alternativa corresponde a otra revisión.")
    detail = check_premises(active, claim)
    if isinstance(signal, Advance):
        _require(claim.choice != "same_decision", "La entrada colectiva ya reúne a los compañeros.")
        fresh = match_advance(active, signal, require_route=claim.choice != "no_opportunity")
        _require(fresh, "El corte no confirma el mismo avance o una vía compatible del titular.")
        # Discovery ordinals and future segment boundaries are never citations.
        ids = [sample.id for sample in fresh.trace]
        resolve_match_evidence(active, None, ids, actor_label=claim.actor, conditional_ids=ids)
        cited = {row["id"] for row in detail["citations"]}
        rows = active["context"]["model_input"]["records"]
        detail["citations"].extend(_reference(key, rows[int(key[1:]) - 1]) for key in ids if key not in cited)
        detail["evidence"].append(
            f"Avance hacia {fresh.site} por {fresh.routes[0][1]} desde el tick {fresh.approach.available} "
            "según el contexto de equipo.")
        if fresh.volumes[-1]:
            detail["evidence"].append(
                f"Al detectar el avance, volumen local {fresh.volumes[-1]} y zona de navegación "
                f"{fresh.approach.area or 'sin confirmar'}.")
    return detail


def _discovery_detail(scan, signal, tick):
    """Only dated background, never use it to justify a personal judgment."""
    refs, facts = [], []
    plant = scan.plant if scan else None
    movement = signal.trace if isinstance(signal, Advance) else (signal.approach or signal.crossing,)
    for row in (*movement, signal.own, plant):
        if row is None or row.available > tick:
            continue
        refs.append(dict(id=row.id, observed=row.observed, available=row.available,
                         access=row.access, condition=row.condition))
        if row is plant:
            facts.append(f"Plantado registrado en el tick {row.available}.")
        elif row is signal.own and row.alive is False:
            facts.append(f"El titular ya había caído en el tick {row.available}.")
        elif row is not signal.own and row.area:
            facts.append(f"Compañero en {row.area} en el tick {row.available} según el contexto de equipo.")
    return dict(cut_archive=signal.archive_ref, scope="discovery", citations=refs, evidence=facts, alternative=None)


def _check_links(original, cards, premises):
    # Reconciliation concerns the review only. Never copy a later state into
    # the earlier cut or use it to formulate a personal correction.
    linked = {row["id"]: (card.signals[0], row) for card, row in zip(original, cards)}
    for card, row in zip(original, cards):
        claim = premises.get(card.id)
        if row["scope"] != "judgment" or claim.choice != "same_decision":
            continue
        other, support = linked.get(claim.support_id, (None, None))
        first = card.signals[0]
        if (support and support["status"] == "fulfilled" and first.ally != other.ally
                and other.approach.available <= claim.tick < other.before_tick
                and first.approach.available <= support["tick"] < first.before_tick):
            row["support_id"] = claim.support_id
        else:
            row.update(status="insufficient", reason="Falta comprobar el apoyo asociado a esta elección.")


def review_round(discovery, assessments, premises, load_cut, *, by_advance=False):
    """Rebuild the inventory and gate every judgment before ranking examples.

    load_cut(round_number, tick) is the local causal compiler. Discovery and
    fresh E-IDs never share scope. An abstention keeps its slot in the review.
    """
    if by_advance:
        scan = None
        original = review_advances(detect_advances(discovery), assessments)
    else:
        scan = detect_entries(discovery)
        original = review_entries(scan, assessments)
    if set(premises) - {card.id for card in original if card.assessment}:
        raise ValueError("premises without a matching review")
    cards = []
    for card in original:
        signal, item = card.selected, card.assessment
        tick = item.cut_tick if item else (signal.approach or signal.crossing).available
        status = card.status
        reason = _REASONS.get(card.reason, "La revisión aún no permite valorar la decisión.")
        detail = _discovery_detail(scan, signal, tick)
        if item and status not in ("pending", "insufficient"):
            claim = premises.get(card.id)
            try:
                detail = dict(scope="judgment", **_inspect(discovery, card, claim, load_cut))
                reason = _READINGS[claim.choice][1]
            except _Unverified as exc:
                status, reason = "insufficient", str(exc)
            except ValueError:
                status, reason = "insufficient", "No se pudo verificar el archivo o sus referencias."
            except (OSError, TimeoutError):
                status, reason = "pending", "No se pudo preparar el corte. Pendiente de revisión."
        cards.append(dict(id=card.id, target=signal.target, ally=signal.ally, tick=tick,
                          status=status, reason=reason, reviewed_status=card.status,
                          publication="candidate" if status == "failed" else "silent", **detail))
    if not by_advance:
        _check_links(original, cards, premises)
    checked = [replace(card, status=row["status"], reason=row["reason"]) for card, row in zip(original, cards)]
    summary = summarize_entries(checked)
    player = [dict(id=row["id"], tick=row["tick"], action=row["alternative"])
              for row in cards if row["id"] in summary["highlights"]]
    return dict(source_alias=discovery["source_alias"], round=discovery["round"], target=discovery["target_label"],
                participant_ref=discovery["participant_ref"], archive_ref=discovery["archive_sha256"],
                cards=cards, summary=summary, player=player)
