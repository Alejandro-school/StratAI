import { fireEvent, render, screen, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, expect, it, vi } from "vitest";
import { ReplayRoundReview } from "./ReplayRoundReview";

const canvas = vi.hoisted(() => vi.fn());
vi.mock("./ReplayCanvas", () => ({ ReplayCanvas: props => { canvas(props); return <div>Mapa</div>; } }));
afterEach(() => {
  vi.restoreAllMocks();
  window.history.replaceState(null, "", "/");
});

const frames = [100, 164, 228, 292].map(tick => ({
  tick, time_remaining: 115 - (tick - 100) / 64,
  players: ["10", "4", "3", "2", "1", "5"].map(id => ({
    steam_id: id, name: "P" + id, team: id === "5" ? "CT" : "T", alive: true,
    health: 100, x: tick, y: 1, z: 0, yaw: 0,
  })),
}));
const data = { metadata: { match_id: "local", map_name: "de_anubis", tick_rate: 64 },
  rounds: [{ round: 3, start_tick: 72, end_tick: 292, frames, events: [] }] };
const labels = { 1: "A1", 2: "A2", 3: "A3", 4: "Tú", 5: "CT1", 10: "A4" };
const statuses = ["fulfilled", "valid_alternative", "excluded", "failed", "insufficient", "pending", "excluded"];
const review = { source_alias: "local", round: 3, target: "T4",
  cards: statuses.map((status, i) => ({
    id: "c" + i, target: "T4", status, tick: 100 + i * 31, ally: i % 2 ? "T2" : "T5",
    reason: "Motivo " + i, evidence: status === "insufficient" ? [] : ["Registro " + i],
    alternative: status === "failed" ? "Alternativa revisada" : null,
    publication: status === "failed" ? "candidate" : "silent",
  })),
};

function open(internal) {
  render(<QueryClientProvider client={new QueryClient()}>
    <ReplayRoundReview data={data} focusId="4" labels={labels} review={internal}
      title="Anubis" initialTick={164} />
  </QueryClientProvider>);
}

it("keeps the normal viewer free of internal judgments", () => {
  open();
  expect(screen.queryByText("Revisión interna")).toBeNull();
});

it("shows a clear empty state on a valid internal review with no entries", () => {
  open({ ...review, cards: [] });
  fireEvent.click(screen.getByText("Revisión interna"));
  expect(screen.getByText(/Sin fichas/)).toBeVisible();
  expect(screen.queryByRole("table")).toBeNull();
});

it("retains all decisions, aliases and reasons, including unscored and silent entries", () => {
  open(review);
  const title = screen.getByText("Revisión interna");
  expect(title.closest("details").open).toBe(false);
  fireEvent.click(title);
  const table = within(screen.getByRole("table"));
  expect(table.getAllByRole("row")).toHaveLength(8);
  expect(table.getAllByText("A4")).toHaveLength(4);
  expect(table.getAllByText("A2")).toHaveLength(3);
  expect(table.queryByText("T5")).toBeNull();
  expect(table.getByText("Datos insuficientes")).toBeVisible();
  expect(table.getByText("Alternativa revisada")).toBeVisible();
  expect(table.getByText("Registro 6")).toBeVisible();
  expect(table.getByText("Motivo 6")).toBeVisible();
  expect(table.getAllByText("Sin aviso")).toHaveLength(6);
  expect(table.getByText("Candidata")).toBeVisible();
  fireEvent.click(title);
  expect(title.closest("details").open).toBe(false);
});

it("pauses at the exact tick, refocuses the target and blocks jumps from both other perspectives", async () => {
  open(review);
  await screen.findByText("Tick 164");
  fireEvent.click(screen.getByRole("button", { name: "Anotar instante" }));
  fireEvent.change(screen.getByLabelText("Nota 1"), { target: { value: "Esperé en A" } });
  fireEvent.click(screen.getByText("Revisión interna"));
  const jump = screen.getByRole("button", { name: /tick 193.*A2/ });
  expect(jump).toHaveAttribute("data-review-tick", "193");
  const perspective = screen.getByLabelText("Perspectiva del replay");
  for (const value of ["observer", "CT"]) {
    fireEvent.change(perspective, { target: { value } });
    expect(jump).toBeDisabled();
    expect(screen.getByText(/Vuelve a Analizar T/)).toBeVisible();
    fireEvent.click(jump);
    expect(canvas.mock.calls.at(-1)[0].tick).toBe(164);
  }
  fireEvent.change(perspective, { target: { value: "T" } });
  fireEvent.click(screen.getByRole("button", { name: "Reproducir" }));
  expect(screen.getByRole("button", { name: "Pausar" })).toBeVisible();
  fireEvent.click(jump);
  expect(canvas.mock.calls.at(-1)[0]).toMatchObject({ tick: 193, focusPlayerId: "4" });
  expect(screen.getByRole("button", { name: "Reproducir" })).toBeVisible();
  expect(screen.getByLabelText("Nota 1")).toHaveValue("Esperé en A");
  expect(screen.getByRole("button", { name: /Equipo T.*tick 164/ })).toBeEnabled();
});

it.each([
  { source_alias: "foreign" }, { round: 2 }, { target: "T2" },
  { cards: [review.cards[0], review.cards[0]] },
  { cards: [review.cards[0], { ...review.cards[1], target: "T3" }] },
  { cards: [review.cards[0], { ...review.cards[1], target: undefined }] },
  ...[{ ally: "CT1" }, { ally: "T4" }, { ally: "T99" }, { tick: 99 }, { tick: 293 },
    { status: "unknown" }, { evidence: [null] }, { publication: "candidate" }]
    .map(patch => ({ cards: [{ ...review.cards[0], ...patch }] })),
])("rejects foreign, contradictory or malformed internal cards without losing the replay (%#)", patch => {
  open({ ...review, ...patch });
  expect(screen.getByRole("alert")).toHaveTextContent("revisión");
  expect(screen.queryByText("Motivo 0")).toBeNull();
  expect(screen.getByRole("button", { name: "Inicio de ronda" })).toBeEnabled();
});

it.each([
  { status: "fulfilled" }, { status: "valid_alternative" }, { status: "excluded" },
  { status: "insufficient" }, { status: "pending" }, { evidence: [] }, { evidence: [" "] },
  { alternative: null }, { alternative: " " },
])("rejects a candidate without a documented failure and an alternative (%#)", patch => {
  const candidate = review.cards.find(card => card.publication === "candidate");
  open({ ...review, cards: [{ ...candidate, ...patch }] });
  expect(screen.getByRole("alert")).toHaveTextContent("revisión");
  expect(screen.queryByText("Candidata")).toBeNull();
});
