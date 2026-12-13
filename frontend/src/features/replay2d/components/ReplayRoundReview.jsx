import { memo, useCallback, useMemo, useRef, useState } from "react";
import { Bookmark, Copy, Play, Trash2 } from "lucide-react";
import Replay2DViewerV2 from "./Replay2DViewerV2";
import { ReplayInternalReview } from "./ReplayInternalReview";
import { createTeamPlayerLabels } from "../domain/replayPlayerLabels";
import "./replayRoundReview.css";

const Player = memo(Replay2DViewerV2);
const perspectives = { T: "Equipo T", CT: "Equipo CT", observer: "Ambos bandos" };

function elapsed(tick, origin, rate) {
  const seconds = Math.max(0, Math.floor((tick - origin) / rate));
  return Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
}

function Notes({ position, origin, rate, heading, jump }) {
  const [start, setStart] = useState(null);
  const [notes, setNotes] = useState([]);
  const [copyState, setCopyState] = useState("");
  const stamp = t => elapsed(t, origin, rate) + " · tick " + t;
  const span = n => stamp(n.tick) + (n.end ? " → " + stamp(n.end) : "");
  const text = [heading, ...notes.map(n => perspectives[n.side] + " · " + span(n) + " — " + n.text)].join("\n");
  const point = { tick: Math.floor(position.tick), side: position.side };
  const changedSide = start && start.side !== point.side;
  function change(next) {
    setNotes(next);
    setCopyState("");
  }
  function add(note) {
    jump(point.tick);
    change([...notes, { ...note, text: "" }]);
    setStart(null);
  }
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setCopyState("copied");
    } catch {
      setCopyState("manual");
    }
  }
  return <section className="rr-notes" aria-label="Notas de revisión">
    <div className="rr-actions">
      <button type="button" onClick={() => add(point)} disabled={!!start}><Bookmark size={15}/>Anotar instante</button>
      {start ? <>
        <button type="button" disabled={changedSide || start.tick >= point.tick}
          onClick={() => add({ ...start, end: point.tick })}>Cerrar tramo</button>
        <button type="button" onClick={() => setStart(null)}>Cancelar tramo</button>
      </> : <button type="button" onClick={() => setStart(point)}>Iniciar tramo</button>}
      {notes.length > 0 && <button type="button" onClick={copy}><Copy size={15}/>Copiar notas</button>}
      <small role="status">{start ? (changedSide ? "Vuelve a la perspectiva inicial para cerrar el tramo." :
        "Desde " + stamp(start.tick) + ". Avanza para cerrarlo.") : copyState === "copied" ?
        "Notas copiadas." : "Las notas son locales. Cópialas antes de cerrar."}</small>
    </div>
    {notes.map((n, i) => <div key={i} className="rr-note">
      <button type="button" disabled={n.side !== position.side} onClick={() => jump(n.tick)}>
        {n.side !== position.side ? "Cambia a " : ""}{perspectives[n.side]} · {span(n)}
      </button>
      <textarea aria-label={"Nota " + (i + 1)} value={n.text} placeholder="¿Qué viste y qué decidiste?"
        onChange={e => change(notes.map((note, j) => j === i ? { ...note, text: e.target.value } : note))}/>
      <button type="button" aria-label={"Quitar nota " + (i + 1)}
        onClick={() => change(notes.filter((_, j) => j !== i))}><Trash2 size={16}/></button>
    </div>)}
    {copyState === "manual" && <label>Selecciona y copia tus notas
      <textarea readOnly aria-label="Texto para copiar" onFocus={e => e.target.select()} value={text}/>
    </label>}
  </section>;
}

// Reuse the production viewer. Marks are navigation aids, never replay events.
export function ReplayRoundReview(props) {
  const { data, focusId, blindReview } = props;
  const round = data?.rounds?.[0];
  const frames = round?.frames;
  const origin = frames?.[0]?.tick;
  // A first pass always starts at the beginning, independent of any previous review.
  const marks = blindReview ? [] : (props.marks ?? []);
  const initialTick = blindReview ? origin : props.initialTick;
  const target = frames?.[0]?.players?.find(p => String(p.steam_id) === String(focusId));
  const rate = data?.metadata?.tick_rate;
  if (data?.rounds?.length !== 1 || !Number.isFinite(rate) || rate <= 0 ||
      !Number.isFinite(origin) || !["T", "CT"].includes(target?.team) ||
      ![initialTick, ...marks.map(m => m.tick)].every(t => Number.isInteger(t) && t >= origin && t <= round.end_tick)) {
    return <p role="alert">No se puede abrir esta ronda. Comprueba el jugador y las marcas de tiempo.</p>;
  }
  return <RoundSession key={[data.metadata.match_id, round.round, focusId, initialTick, Boolean(blindReview)].join("/")}
    {...props} initialTick={initialTick} round={round} rate={rate} origin={origin} side={target.team} marks={marks}/>;
}

function RoundSession({ data, title, focusId, labels, initialTick, marks, mapImageSources, round, rate, origin, side, review, blindReview }) {
  const [position, setPosition] = useState({ tick: initialTick, side });
  const [control, setControl] = useState({ round: round.round, tick: initialTick, play: false, focusPlayerId: focusId });
  const jump = (tick, play = false) => setControl({ round: round.round, tick, play });
  const active = marks.findLast(mark => mark.tick <= position.tick);
  const teamLabels = useMemo(() => createTeamPlayerLabels(round.frames[0].players), [round]);
  const playerLabel = teamLabels[focusId];
  const viewer = useRef(null);
  const jumpToCard = useCallback(tick => {
    setControl({ round: round.round, tick, play: false, focusPlayerId: focusId });
    viewer.current?.scrollIntoView?.({ block: "nearest" });
  }, [round.round, focusId]);
  const formatTime = useCallback(tick => elapsed(tick, origin, rate), [origin, rate]);
  return <div className="rr-review">
    <header className="rr-head">
      <h1>{title}</h1>
      <span className="rr-player">{blindReview ? labels?.[focusId] ?? playerLabel : <>★ Tú · {playerLabel}</>}</span>
      <span className="rr-view">{perspectives[position.side]} · {position.side === "observer" ?
        "Información completa de la replay" : blindReview ? "Visión de equipo, puede superar lo que sabía el jugador" : "Visión de equipo, puede superar lo que sabías"}</span>
      <strong className="rr-time" title="Tiempo desde el fin de compra">{elapsed(position.tick, origin, rate)}</strong>
    </header>
    <nav className="rr-marks" aria-label="Momentos de la ronda">
      <button type="button" onClick={() => jump(origin)}>Inicio de ronda</button>
      {marks.length > 0 && <button type="button" className="rr-play" onClick={() => jump(marks[0].tick, true)}>
        <Play size={14} fill="currentColor"/>Ver jugada</button>}
      {marks.map(m => <button key={m.tick} type="button" aria-current={m === active ? "time" : undefined}
        onClick={() => jump(m.tick)} title={"Tick " + m.tick}>
        <b>{elapsed(m.tick, origin, rate)}</b> {m.label}
      </button>)}
    </nav>
    {!blindReview && review != null && <ReplayInternalReview review={review} source={data.metadata.match_id} round={round}
      target={playerLabel} teamLabels={teamLabels} labels={labels} side={side} perspective={position.side}
      formatTime={formatTime} jump={jumpToCard} />}
    <div ref={viewer}>
      <Player roundReview lockPerspective={Boolean(blindReview)} replayData={data} initialRound={round.round} initialPerspective={side}
        playerLabels={labels} mapImageSources={mapImageSources} externalControl={control} onPositionChange={setPosition} />
    </div>
    {blindReview ? blindReview({ position, jump }) :
      <Notes position={position} origin={origin} rate={rate} heading={title + " · R" + round.round} jump={jump} />}
  </div>;
}
