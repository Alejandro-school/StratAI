// Same-origin transport. The delivered HTML pins these exact bytes with SRI.
'use strict';
async function reviewRequest(method, body) {
  const response = await fetch(method === 'POST' ? './original' : './receipt', {
    method, credentials: 'omit', cache: 'no-store', redirect: 'error',
    headers: method === 'POST' ? { 'Content-Type': 'application/json' } : {},
    ...(method === 'POST' ? { body } : {}),
    signal: AbortSignal.timeout(10000),
  });
  const result = await response.json();
  if (!response.ok) throw new Error('No se confirmó el registro (' + response.status + ').');
  return result;
}
