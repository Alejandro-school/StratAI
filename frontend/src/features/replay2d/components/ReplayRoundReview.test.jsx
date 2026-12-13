import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, expect, it, vi } from "vitest";
import { ReplayRoundReview } from "./ReplayRoundReview";
import { ReplayToolbar } from "./ReplayToolbar";
import { ReplayRosterPanel } from "./ReplayRosterPanel";

const canvas = vi.hoisted(() => vi.fn());
vi.mock("./ReplayCanvas", () => ({ ReplayCanvas: props => { canvas(props); return <div>Mapa</div>; } }));
afterEach(() => { vi.restoreAllMocks(); window.history.replaceState(null, "", "/"); });

const times = [100, 164, 228, 292];
const frames = times.map(tick => ({
  tick, time_remaining: 115 - (tick - 100) / 64,
  players: ["1", "2", "3"].map(id => ({
    steam_id: id, name: "P0" + id, team: id === "3" ? "CT" : "T", alive: true,
    health: 100, x: tick, y: 1, z: 0, yaw: 0,
  })),
}));
const data = { metadata: { map_name: "de_anubis", tick_rate: 64 },
  rounds: [{ round: 3, start_tick: 72, end_tick: 292, frames, events: [] }] };
const marks = [{ tick: 164, label: "Puente" }, { tick: 228, label: "Entrada" }];
function open(source = data, props = {}) {
  render(<QueryClientProvider client={new QueryClient()}>
    <ReplayRoundReview data={source} focusId="1" labels={{ 1: "Tú", 2: "A4", 3: "CT1" }}
      title="Anubis" marks={marks} initialTick={164} {...props} />
  </QueryClientProvider>);
}

it("mounts the frontend at the real round and tick with aliases, no invented score or observer leakage", async () => {
  open();
  await waitFor(() => expect(canvas.mock.calls.at(-1)?.[0].tick).toBe(164));
  const view = canvas.mock.calls.at(-1)[0];
  expect(view.frame.players.map(p => p.name)).toEqual(["Tú", "A4"]);
  expect(view.frame.players.map(p => p.display_number)).toEqual(["★", 4]);
  expect(view.focusPlayerId).toBe("1");
  expect(screen.getByLabelText("Perspectiva del replay")).toHaveValue("T");
  expect(screen.getByLabelText("Timeline de la ronda")).toBeVisible();
  expect(screen.getByRole("button", { name: "Datos de esta vista" })).toBeVisible();
  expect(document.querySelector(".r2-round-switcher strong")).toHaveTextContent("3");
  expect(screen.queryByLabelText(/Marcador CT/)).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: /0:02.*Entrada/ }));
  expect(canvas.mock.calls.at(-1)[0].tick).toBe(228);
  expect(screen.getByRole("button", { name: "Reproducir" })).toBeVisible();
  fireEvent.change(screen.getByLabelText("Perspectiva del replay"), { target: { value: "observer" } });
  expect(canvas.mock.calls.at(-1)[0].frame.players.map(p => p.name)).toContain("CT1");
  expect(screen.getByText(/Ambos bandos/)).toBeVisible();
});

function blindReview({ position, jump }) {
  return <button type="button" onClick={() => jump(193)}>
    Mi marca · {position.side} · {position.tick}
  </button>;
}

it("starts a blind review on the first frame without exposing prior marks, cards or observer controls", async () => {
  window.history.replaceState(null, "", "/?round=3&tick=228&focusPlayer=3");
  canvas.mockClear();
  open(data, {
    blindReview, labels: { 1: "Participante", 2: "A4", 3: "CT1" },
    review: { source_alias: "previous-review", cards: [] },
  });
  await screen.findByText("Tick 100");
  expect(screen.getByRole("button", { name: "Mi marca · T · 100" })).toBeVisible();
  expect(document.querySelector(".rr-player")).toHaveTextContent("Participante");
  expect(screen.queryByText(/Puente|Entrada|Revisión interna/)).not.toBeInTheDocument();
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  expect(screen.queryByLabelText("Notas de revisión")).not.toBeInTheDocument();
  expect(screen.queryByLabelText("Perspectiva del replay")).not.toBeInTheDocument();
  expect(screen.queryByLabelText("Timeline de la ronda")).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Datos de esta vista" })).not.toBeInTheDocument();
  const views = canvas.mock.calls.map(([view]) => view).filter(view => view.frame);
  expect(views.length).toBeGreaterThan(0);
  for (const view of views) {
    expect(view.tick).toBe(100);
    expect(view.frame.players.map(p => p.name)).toEqual(["Participante", "A4"]);
    expect(view.frames.map(frame => frame.tick)).toEqual([100]);
  }
  expect(views.at(-1).focusPlayerId).toBe("1");
});

it("reports the exact blind review tick and pauses playback without showing the following frame", async () => {
  const future = { type: "kill", tick: 228, victim_id: "2", victim_team: "T", killer_id: "3" };
  const source = { ...data, rounds: [{ ...data.rounds[0], events: [future] }] };
  open(source, { blindReview, marks: [{ tick: 999, label: "Marca obsoleta" }] });
  await screen.findByText("Tick 100");
  fireEvent.click(screen.getByRole("button", { name: "Reproducir" }));
  expect(screen.getByRole("button", { name: "Pausar" })).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: /Mi marca · T/ }));
  expect(screen.getByRole("button", { name: "Mi marca · T · 193" })).toBeVisible();
  expect(screen.getByRole("button", { name: "Reproducir" })).toBeVisible();
  const view = canvas.mock.calls.at(-1)[0];
  expect(view.tick).toBe(193);
  expect(view.frame.tick).toBe(164);
  expect(view.frames.map(frame => frame.tick)).toEqual([100, 164]);
  expect(view.events).toEqual([]);
  expect(view.frame.players.find(p => p.name === "A4").alive).toBe(true);
});

it("clears the previous observer view when the same round switches to blind review", async () => {
  const client = new QueryClient();
  const session = review => <QueryClientProvider client={client}>
    <ReplayRoundReview data={data} title="Anubis" initialTick={100} focusId="1"
      labels={{ 1: "Tú", 2: "A4", 3: "CT1" }} marks={marks} blindReview={review} />
  </QueryClientProvider>;
  const { rerender } = render(session());
  await screen.findByText("Tick 100");
  fireEvent.change(screen.getByLabelText("Perspectiva del replay"), { target: { value: "observer" } });
  fireEvent.click(screen.getByRole("button", { name: /0:02.*Entrada/ }));
  expect(canvas.mock.calls.at(-1)[0].frame.players.map(p => p.name)).toContain("CT1");
  canvas.mockClear();
  rerender(session(blindReview));
  await screen.findByText("Tick 100");
  expect(screen.getByRole("button", { name: "Mi marca · T · 100" })).toBeVisible();
  const framesShown = canvas.mock.calls.map(([view]) => view.frame).filter(Boolean);
  expect(framesShown.length).toBeGreaterThan(0);
  for (const frame of framesShown) {
    expect(frame.tick).toBe(100);
    expect(frame.players.map(p => p.team)).toEqual(["T", "T"]);
  }
});

it("retains the tick and perspective of each note, refuses reversed ranges and offers a manual copy", async () => {
  open();
  await screen.findByText("Tick 164");
  fireEvent.click(screen.getByRole("button", { name: "Iniciar tramo" }));
  fireEvent.click(screen.getByRole("button", { name: /Inicio de ronda/ }));
  fireEvent.click(screen.getByRole("button", { name: "Retroceder 5 segundos" }));
  expect(canvas.mock.calls.at(-1)[0].tick).toBe(100);
  expect(screen.getByRole("button", { name: "Cerrar tramo" })).toBeDisabled();
  fireEvent.click(screen.getByRole("button", { name: /0:02.*Entrada/ }));
  fireEvent.click(screen.getByRole("button", { name: "Cerrar tramo" }));
  fireEvent.change(screen.getByLabelText("Nota 1"), { target: { value: "Esperé apoyo" } });
  fireEvent.click(screen.getByRole("button", { name: "Copiar notas" }));
  expect((await screen.findByLabelText("Texto para copiar")).value).toContain("Esperé apoyo");
  expect(screen.getByLabelText("Texto para copiar").value).toMatch(/tick 164.*tick 228/);
  fireEvent.click(screen.getByRole("button", { name: "Anotar instante" }));
  expect(screen.getByLabelText("Nota 2")).toBeVisible();
  fireEvent.change(screen.getByLabelText("Perspectiva del replay"), { target: { value: "observer" } });
  expect(screen.getByRole("button", { name: /Cambia a Equipo T.*tick 164/ })).toBeDisabled();
});

it("does not substitute another round if the review has no usable data", () => {
  open({ ...data, rounds: [] });
  expect(screen.getByRole("alert")).toHaveTextContent("ronda");
});

it("labels only available own-team areas from the demo when map locations are unavailable", () => {
  const player = { ...frames[0].players[0], knowledge: "own_team_snapshot", availability_tick: 100,
    place: { status: "unavailable", candidates: [] },
    last_nav_area: { name: "Bridge", source: "canonical.player_states", observation_tick: 99, availability_tick: 100 } };
  const panel = p => <ReplayRosterPanel players={[p]} tScore={null} ctScore={null}/>;
  const { rerender } = render(panel(player));
  expect(screen.getByText("Bridge · demo")).toBeVisible();
  for (const patch of [{ availability_tick: 101 }, { observation_tick: 101 }, { source: "raw" }]) {
    rerender(panel({ ...player, last_nav_area: { ...player.last_nav_area, ...patch } }));
    expect(screen.queryByText("Bridge · demo")).toBeNull();
  }
  rerender(panel({ ...player, knowledge: "calculated_visual_contact" }));
  expect(screen.queryByText("Bridge · demo")).toBeNull();
});

it("distinguishes an unavailable projected round clock from zero time", () => {
  const toolbar = remaining => <ReplayToolbar restricted playbackRate={1} layers={{}} tick={193}
    frame={{ round_context: {}, time_remaining: remaining }} />;
  const { container, rerender } = render(toolbar(null));
  const readout = () => container.querySelector(".r2-clock-readout strong").textContent;
  expect(readout()).toBe("—");
  rerender(toolbar(0));
  expect(readout()).toBe("0:00");
});
