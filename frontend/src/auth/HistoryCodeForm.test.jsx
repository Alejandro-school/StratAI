import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import HistoryCodeForm from './HistoryCodeForm';

const sharecode = 'CSGO-AAAAA-BBBBB-CCCCC-DDDDD-EEEEE';
const response = (body, status = 200) => Promise.resolve({
  ok: status < 400, status, json: async () => body,
});

function renderForm() {
  return render(
    <MemoryRouter initialEntries={['/history-code']}>
      <Routes>
        <Route path="/history-code" element={<HistoryCodeForm />} />
        <Route path="/dashboard" element={<div>Dashboard listo</div>} />
        <Route path="/bot-instructions" element={<div>Paso de amistad obsoleto</div>} />
      </Routes>
    </MemoryRouter>,
  );
}

function submit(value = sharecode) {
  fireEvent.change(screen.getByLabelText(/Código de autenticación/), { target: { value: 'AUTH-CODE-TEST' } });
  fireEvent.change(screen.getByLabelText(/Código de la partida inicial/), { target: { value } });
  fireEvent.click(screen.getByRole('button', { name: 'Guardar y Continuar' }));
}

afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); });

describe('History setup without Steam friendship', () => {
  it.each([
    ['Steam Support token', sharecode],
    ['Steam match link', `steam://rungame/730/76561202255233023/+csgo_download_match%20${sharecode}`],
  ])('validates the history using the %s and enters the dashboard directly', async (_label, input) => {
    const fetchMock = vi.fn()
      .mockImplementationOnce(() => response({ status: 'queued', discovery_job_id: 'job-1' }, 202))
      .mockImplementationOnce(() => response({ configured: true, credential_status: 'configured' }));
    vi.stubGlobal('fetch', fetchMock);
    renderForm();
    expect(screen.getByRole('link', { name: 'Soporte de Steam' })).toHaveAttribute(
      'href', 'https://help.steampowered.com/es/wizard/HelpWithGameIssue/?appid=730&issueid=128',
    );
    expect(screen.getByText(/tu última partida completada/)).toBeVisible();
    submit(input);

    expect(await screen.findByText('Dashboard listo')).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(fetchMock.mock.calls[0][1]).toMatchObject({
      credentials: 'include', method: 'POST',
      body: JSON.stringify({ auth_code: 'AUTH-CODE-TEST', known_code: sharecode }),
    });
  });

  it('rejects invalid starting codes before sending credentials', async () => {
    vi.stubGlobal('fetch', vi.fn());
    renderForm();
    submit('invalid');
    expect(await screen.findByRole('alert')).toHaveTextContent('Pega el código CSGO');
    expect(fetch).not.toHaveBeenCalled();
  });

  it('stops immediately when the session has expired during validation', async () => {
    vi.stubGlobal('fetch', vi.fn()
      .mockImplementationOnce(() => response({ status: 'queued' }, 202))
      .mockImplementationOnce(() => response({ detail: 'Usuario no autenticado.' }, 401)));
    renderForm();
    submit();

    expect(await screen.findByRole('alert')).toHaveTextContent(/sesión/i);
    expect(screen.queryByText('Dashboard listo')).not.toBeInTheDocument();
    expect(fetch).toHaveBeenCalledTimes(2);
  });

  it('cancels validation requests when leaving the form', async () => {
    let validationSignal;
    vi.stubGlobal('fetch', vi.fn()
      .mockImplementationOnce(() => response({ status: 'queued' }, 202))
      .mockImplementationOnce((_url, options) => {
        validationSignal = options?.signal;
        return new Promise(() => {});
      }));
    const view = renderForm();
    submit();
    await waitFor(() => expect(fetch).toHaveBeenCalledTimes(2));
    view.unmount();
    expect(validationSignal?.aborted).toBe(true);
  });
});
