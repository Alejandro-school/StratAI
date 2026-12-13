import React, { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import matchesApi from '../features/matches/api/matchesApi';
import { readShareCode } from '../features/matches/shareCode';
import '../styles/Auth/codeForm.css';

export default function HistoryBackfillForm() {
  const [value, setValue] = useState('');
  const [invalid, setInvalid] = useState(false);
  const request = useMutation({ mutationFn: matchesApi.backfill, retry: false });

  function submit(event) {
    event.preventDefault();
    if (request.isPending || request.isSuccess) return;
    const code = readShareCode(value);
    setInvalid(!code);
    if (code) request.mutate(code);
  }

  let error = '';
  if (invalid) error = 'Pega el código CSGO de la partida o su enlace de Steam.';
  if (request.isError) {
    const detail = request.error?.payload?.detail;
    error = typeof detail === 'string' ? detail : 'No se pudo iniciar la importación. Inténtalo de nuevo.';
  }

  return (
    <main className="codeform-page">
      <form className="form-container history-backfill-form" onSubmit={submit}>
        <header className="form-header">
          <h1>Importar partidas anteriores</h1>
          <p className="subtitle">StratAI buscará esa partida y las posteriores con tu acceso de Steam actual.</p>
        </header>
        <div className="input-group">
          <label htmlFor="older-sharecode" className="label-text">Código de la partida inicial</label>
          <p id="older-sharecode-help" className="label-hint">En CS2, abre Ver → Tus partidas. Selecciona la partida más antigua del último mes que quieras importar y copia su código o enlace para compartir.</p>
          <input id="older-sharecode" className="form-input" type="text" autoComplete="off"
            placeholder="CSGO-XXXXX-XXXXX-XXXXX-XXXXX-XXXXX" value={value}
            aria-describedby="older-sharecode-help" aria-invalid={invalid} disabled={request.isPending}
            onChange={event => {
              setValue(event.target.value);
              setInvalid(false);
              request.reset();
            }} />
        </div>
        <button className="submit-btn" type="submit" disabled={!value.trim() || request.isPending || request.isSuccess}>
          {request.isPending ? 'Solicitando…' : 'Buscar desde esta partida'}
        </button>
        {error && <p role="alert" className="error-message">{error}</p>}
        {request.isSuccess && <p role="status">Búsqueda en cola. Las partidas con demo disponible aparecerán en tu historial cuando termine su análisis.</p>}
        <Link className="history-backfill-link" to="/history-games">Volver a mi historial</Link>
      </form>
    </main>
  );
}
