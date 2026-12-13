import { memo } from "react";
import "./replayInternalReview.css";

const decisions = {
  fulfilled: "Cumplida",
  failed: "Fallida",
  excluded: "Descartada",
  pending: "Pendiente",
  insufficient: "Datos insuficientes",
  valid_alternative: "Alternativa válida",
};
const hasText = value => typeof value === "string" && value.trim().length > 0;

function matchesRound(review, source, round, target, allies) {
  if (!hasText(source) || review.source_alias !== source || !Number.isInteger(review.round) ||
      review.round !== round.round || !hasText(target) || review.target !== target ||
      !Array.isArray(review.cards)) return false;

  const seen = new Set();
  for (const card of review.cards) {
    if (!hasText(card?.id) || seen.has(card.id) || card.target !== review.target || !hasText(allies.get(card.ally)) ||
        !Number.isSafeInteger(card.tick) || card.tick < round.frames[0].tick || card.tick > round.end_tick ||
        !hasText(card.status) || !Object.hasOwn(decisions, card.status) || !hasText(card.reason) ||
        !Array.isArray(card.evidence) || !card.evidence.every(hasText) ||
        !(card.alternative === null || hasText(card.alternative))) return false;
    if (card.publication !== "silent" && !(card.publication === "candidate" && card.status === "failed" &&
        card.evidence.length && card.alternative)) return false;
    seen.add(card.id);
  }
  return true;
}

export const ReplayInternalReview = memo(function ReplayInternalReview({
  review, source, round, target, teamLabels, labels, side, perspective, formatTime, jump,
}) {
  const allies = new Map(round.frames[0].players
    .filter(p => p.team === side && teamLabels[p.steam_id] !== target)
    .map(p => [teamLabels[p.steam_id], labels?.[p.steam_id]]));

  // Never show a partial review or attach another player's judgment to this replay.
  if (!matchesRound(review, source, round, target, allies)) {
    return <p role="alert">No se puede asociar la revisión con esta ronda y este jugador. Comprueba las fichas.</p>;
  }
  const { cards } = review;
  const blocked = side !== perspective;
  return <details className="rr-internal">
    <summary>
      <span>Revisión interna</span>
      <small>{target} · {cards.length} {cards.length === 1 ? "ficha" : "fichas"}</small>
    </summary>
    {cards.length === 0 ? <p>Sin fichas para esta ronda.</p> : <>
      <p>Perspectiva {side} · Los motivos y las candidatas son de uso interno. Cada instante abre la replay en pausa.</p>
      {blocked && <p role="status">Vuelve a Analizar {side} para saltar a un instante desde la perspectiva revisada.</p>}
      <table aria-label={"Fichas de acompañamiento de " + target}>
        <thead><tr>
          <th scope="col">Instante</th>
          <th scope="col">Aliado</th>
          <th scope="col">Estado</th>
          <th scope="col">Motivo y evidencia</th>
          <th scope="col">Alternativa</th>
          <th scope="col">Salida</th>
        </tr></thead>
        <tbody>{cards.map(card => {
          const ally = allies.get(card.ally);
          const time = formatTime(card.tick);
          return <tr key={card.id}>
            <td data-label="Instante">
              <button type="button" data-review-tick={card.tick} disabled={blocked}
                aria-label={`Ir a ${time} · tick ${card.tick} · ${ally}`} onClick={() => jump(card.tick)}>
                {time}<small>tick {card.tick}</small>
              </button>
            </td>
            <td data-label="Aliado"><strong>{ally}</strong></td>
            <td data-label="Estado">{decisions[card.status]}</td>
            <td data-label="Motivo y evidencia">
              <p>{card.reason}</p>
              {card.evidence.length > 0 && <ul>{card.evidence.map((entry, i) => <li key={i}>{entry}</li>)}</ul>}
            </td>
            <td data-label="Alternativa">{card.alternative ?? "—"}</td>
            <td data-label="Salida">{card.publication === "candidate" ? "Candidata" : "Sin aviso"}</td>
          </tr>;
        })}</tbody>
      </table>
    </>}
  </details>;
});
