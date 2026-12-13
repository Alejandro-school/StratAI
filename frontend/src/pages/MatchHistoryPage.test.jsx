import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import matchesApi from '../features/matches/api/matchesApi';
import { matchKeys } from '../features/matches/queries/matchQueries';
import MatchHistoryPage from './MatchHistoryPage';

vi.mock('../auth/useAuth', () => ({ useAuth: () => ({ user: { steam_id: 'test-account' } }) }));
vi.mock('../components/Layout/NavigationFrame', () => ({ default: ({ children }) => children }));
vi.mock('../features/matches/api/matchesApi', () => ({
  default: { getAll: vi.fn(), discover: vi.fn() },
}));

const lastFetchKey = 'lastMatchFetch:test-account';

beforeEach(() => {
  const entries = new Map();
  vi.stubGlobal('localStorage', {
    getItem: key => entries.get(key) ?? null,
    setItem: (key, value) => entries.set(key, value),
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.resetAllMocks();
});

function renderHistory(client = new QueryClient({ defaultOptions: { queries: { retry: false } } })) {
  return render(
    <MemoryRouter>
      <QueryClientProvider client={client}><MatchHistoryPage /></QueryClientProvider>
    </MemoryRouter>,
  );
}

it('links to Steam history setup when automatic discovery requires codes', async () => {
  matchesApi.getAll.mockResolvedValue([]);
  matchesApi.discover.mockRejectedValue({ status: 409 });
  renderHistory();

  expect(await screen.findByRole('link', { name: 'Configurar códigos de Steam' }))
    .toHaveAttribute('href', '/history-code');
  expect(screen.queryByRole('link', { name: 'Importar partidas anteriores' })).not.toBeInTheDocument();
  expect(localStorage.getItem(lastFetchKey)).toBeNull();
});

it('explains a temporary failure after clicking Buscar partidas', async () => {
  localStorage.setItem(lastFetchKey, String(Date.now()));
  matchesApi.getAll.mockResolvedValue([]);
  matchesApi.discover.mockRejectedValue({ status: 503 });
  renderHistory();
  fireEvent.click(await screen.findByRole('button', { name: /Buscar partidas/ }));

  expect(await screen.findByText(/No se pudo iniciar la búsqueda en Steam/)).toBeVisible();
  expect(screen.queryByRole('link', { name: /Configurar códigos/ })).toBeNull();
});

it.each([
  [{ stage: 'failed', error_code: 'history_backfill_seed_invalid' }, /rechazado el código de la partida anterior/],
  [{ stage: 'failed', error_code: 'history_backfill_failed' }, /búsqueda de partidas anteriores/],
  [{ stage: 'discovery_completed', source: 'history_backfill', discovered: 3 }, /ha encontrado 3 partidas desde el código/],
  [{ stage: 'retry_wait', failed_stage: 'analyzing' }, /demo ya está descargada.*reintentará el análisis/],
  [{ stage: 'failed', failed_stage: 'analyzing', error_code: 'AxiosError' }, /demo se descargó.*análisis no pudo terminar/],
  [{ stage: 'failed', error_code: 'cdn_tls_unavailable' }, /conexión segura con el servidor de la demo/],
  [{ stage: 'failed', error_code: 'cdn_http_permission_required' }, /importación por HTTP está desactivada para tu cuenta/],
  [{ stage: 'failed', error_code: 'replay_membership_unverified' }, /comprobar que la demo corresponde a tu partida de Steam/],
  [{ stage: 'completed', transport: 'http' }, /HTTP sin cifrar.*jugadores coinciden con el registro de Steam/],
  [{ stage: 'completed' }, /^Partida procesada\.$/],
])('shows the import status for %j without asking for new Steam codes', async (job, message) => {
  localStorage.setItem(lastFetchKey, String(Date.now()));
  matchesApi.getAll.mockResolvedValue([]);
  let stream;
  vi.stubGlobal('EventSource', class extends EventTarget {
    constructor() { super(); stream = this; }
    close() {}
  });
  renderHistory();
  await screen.findByRole('button', { name: /Buscar partidas/ });
  act(() => stream.dispatchEvent(new MessageEvent('snapshot', {
    data: JSON.stringify({ jobs: [job] }),
  })));

  expect(await screen.findByRole('status')).toHaveTextContent(message);
  expect(screen.queryByRole('link', { name: /Configurar códigos/ })).toBeNull();
});

it('keeps undated matches last in a stable order in both views and excludes them from Hoy', async () => {
  localStorage.setItem(lastFetchKey, String(Date.now()));
  const today = new Date().toISOString();
  matchesApi.getAll.mockResolvedValue([
    { match_id: 'unknown-b', match_date: 'invalid-date', map_name: 'de_nuke', processed_at: today },
    { match_id: 'dated', match_date: today, map_name: 'de_mirage' },
    { match_id: 'unknown-a', map_name: 'de_dust2', processed_at: today },
  ]);
  renderHistory();
  const undatedGroup = (await screen.findByText('Fecha no disponible')).closest('.timeline-group');
  expect(Array.from(undatedGroup.querySelectorAll('.map-name'), map => map.textContent)).toEqual(['Dust2', 'Nuke']);
  const todayGroup = screen.getByText('Hoy').closest('.timeline-group');
  expect(within(todayGroup).getByText('Mirage')).toBeVisible();
  fireEvent.click(screen.getByTitle('Vista de tabla'));
  const rows = within(await screen.findByRole('table')).getAllByRole('row').slice(1);
  expect(rows.map(row => row.querySelector('.map-name').textContent)).toEqual(['MIRAGE', 'DUST2', 'NUKE']);
  expect(screen.getAllByRole('cell', { name: 'Fecha no disponible' })).toHaveLength(2);
  fireEvent.click(screen.getByRole('button', { name: 'Fecha' }));
  fireEvent.click(screen.getByRole('button', { name: 'Hoy' }));
  expect(screen.queryByRole('cell', { name: 'Fecha no disponible' })).not.toBeInTheDocument();
  expect(screen.getByRole('cell', { name: 'MIRAGE' })).toBeVisible();
});

it('refreshes a cached list for the current account after an accepted search without a new processing event', async () => {
  localStorage.setItem(lastFetchKey, String(Date.now()));
  const client = new QueryClient();
  client.setQueryData(matchKeys.list('test-account'), []);
  matchesApi.discover.mockResolvedValue({ status: 'queued' });
  matchesApi.getAll.mockResolvedValue([]);
  renderHistory(client);
  expect(matchesApi.getAll).not.toHaveBeenCalled();
  fireEvent.click(await screen.findByRole('button', { name: /Buscar partidas/ }));

  await waitFor(() => expect(matchesApi.getAll).toHaveBeenCalledOnce());
  expect(await screen.findByText('Búsqueda solicitada a Steam.')).toBeVisible();
  expect(screen.getByRole('link', { name: 'Importar partidas anteriores' }))
    .toHaveAttribute('href', '/history-backfill');
});

it('gives a retry option when the personal list is unavailable', async () => {
  localStorage.setItem(lastFetchKey, String(Date.now()));
  matchesApi.getAll.mockRejectedValueOnce({ status: 503 }).mockResolvedValueOnce([]);
  renderHistory();
  expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo cargar tu historial');
  fireEvent.click(screen.getByRole('button', { name: 'Reintentar' }));
  expect(await screen.findByText('No hay partidas')).toBeVisible();
});

it('refreshes recovered matches and retains a new completion arriving during that refresh', async () => {
  localStorage.setItem(lastFetchKey, String(Date.now()));
  const cached = new QueryClient();
  cached.setQueryData(matchKeys.list('test-account'), []);
  let stream;
  vi.stubGlobal('EventSource', class extends EventTarget {
    constructor() { super(); stream = this; }
    close() {}
  });
  let finishFirstRequest;
  matchesApi.getAll.mockImplementationOnce(() => new Promise(resolve => { finishFirstRequest = resolve; }))
    .mockResolvedValue([{ match_id: 'recovered', map_name: 'de_nuke' }, { match_id: 'new', map_name: 'de_mirage' }]);
  renderHistory(cached);
  const emit = data => act(() => stream.dispatchEvent(new MessageEvent('pipeline', { data: JSON.stringify(data) })));
  emit({ job_id: 'scan', stage: 'discovery_completed', restored: 1, discovered: 0 });
  expect(await screen.findByText(/recuperado 1 partida ya analizada/)).toBeVisible();
  await waitFor(() => expect(matchesApi.getAll).toHaveBeenCalledOnce());
  emit({ job_id: 'new', stage: 'completed' });
  expect(await screen.findByText('2 partidas analizadas')).toBeVisible();
  await act(async () => finishFirstRequest([{ match_id: 'recovered', map_name: 'de_nuke' }]));
  expect(screen.getByText('2 partidas analizadas')).toBeVisible();
  expect(matchesApi.getAll).toHaveBeenCalledTimes(2);
});
