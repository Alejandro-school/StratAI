import { fireEvent, render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, expect, it, vi } from 'vitest';
import HistoryBackfillForm from './HistoryBackfillForm';

const sharecode = 'CSGO-aaaaa-BBBBB-ccccc-DDDDD-eeeee';
const response = (body, status) => ({ ok: status < 400, status, json: async () => body });

function renderForm() {
  return render(
    <MemoryRouter>
      <QueryClientProvider client={new QueryClient()}><HistoryBackfillForm /></QueryClientProvider>
    </MemoryRouter>,
  );
}

function enter(value) {
  fireEvent.change(screen.getByLabelText('Código de la partida inicial'), { target: { value } });
  fireEvent.click(screen.getByRole('button', { name: 'Buscar desde esta partida' }));
}

afterEach(() => vi.unstubAllGlobals());

it.each([sharecode, `steam://rungame/730/76561202255233023/+csgo_download_match%20${sharecode}`])(
  'posts just the historical code for the signed-in user from %s', async input => {
    const fetchMock = vi.fn().mockResolvedValue(response({ status: 'queued', discovery_job_id: 'backfill-test' }, 202));
    vi.stubGlobal('fetch', fetchMock);
    renderForm();
    enter(input);

    expect(await screen.findByRole('status')).toHaveTextContent('Búsqueda en cola');
    expect(fetchMock).toHaveBeenCalledOnce();
    expect(fetchMock).toHaveBeenCalledWith(
      expect.stringMatching(/\/steam\/history-backfill$/),
      expect.objectContaining({ method: 'POST', credentials: 'include', body: JSON.stringify({ known_code: sharecode }) }),
    );
    expect(screen.getByRole('button', { name: 'Buscar desde esta partida' })).toBeDisabled();
    expect(screen.getByRole('link', { name: 'Volver a mi historial' })).toHaveAttribute('href', '/history-games');
  },
);

it('allows correcting an invalid code before sending a request and retrying an unavailable service', async () => {
  const fetchMock = vi.fn()
    .mockResolvedValueOnce(response({ detail: 'Steam no está disponible.' }, 503))
    .mockResolvedValueOnce(response({ status: 'queued' }, 202));
  vi.stubGlobal('fetch', fetchMock);
  renderForm();
  enter(`https://example.com/${sharecode}`);
  expect(await screen.findByRole('alert')).toHaveTextContent('Pega el código CSGO');
  expect(fetchMock).not.toHaveBeenCalled();
  enter(sharecode);
  expect(await screen.findByRole('alert')).toHaveTextContent('Steam no está disponible.');
  fireEvent.click(screen.getByRole('button', { name: 'Buscar desde esta partida' }));
  expect(await screen.findByRole('status')).toHaveTextContent('Búsqueda en cola');
  expect(fetchMock).toHaveBeenCalledTimes(2);
});
