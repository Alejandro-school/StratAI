// This transport runs inside the existing review script; no network or storage API.
const portableFields = ['interpretation', 'alternatives', 'evidence-input', 'limits', 'exposure', 'minutes'];
const responseKeys = ['interpretation', 'alternatives', 'evidence', 'limits', 'exposure', 'minutes'];
let savedPortableResponse = null;
let portableReady = false;
async function responseHash(text) {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, '0')).join('');
}
function checkPortableResponse(record) {
  if (!record || typeof record.response !== 'string' || new TextEncoder().encode(record.response).length > 2 * 1024 * 1024)
    throw new Error('Lectura guardada inválida.');
  const response = JSON.parse(record.response);
  if (response.delivery_id !== packet.delivery_id || response.stage !== packet.stage || response.evidence_id !== packet.evidence_id ||
      (packet.previous ? response.prior_original_sha256 !== packet.previous.sha256 : 'prior_original_sha256' in response))
    throw new Error('La lectura pertenece a otra entrega.');
  if (responseKeys.slice(0, 4).some(key => typeof response[key] !== 'string' || response[key].length > 16000) ||
      ['interpretation', 'evidence', 'limits'].some(key => !response[key].trim()) ||
      !['unknown', 'previously_exposed', 'no_recall'].includes(response.exposure) ||
      !Number.isFinite(response.minutes) || response.minutes < 0 || response.minutes > 1440 ||
      typeof response.authored_at !== 'string' || !Number.isFinite(Date.parse(response.authored_at)))
    throw new Error('La lectura guardada no cumple el formulario.');
  return response;
}
async function restorePortableResponse() {
  byId('save').disabled = true;
  try {
    const record = JSON.parse(byId('portable-response').textContent);
    if (record !== null) {
      const response = checkPortableResponse(record);
      if (await responseHash(record.response) !== record.sha256) throw new Error('El hash de la lectura no coincide.');
      portableFields.forEach((id, i) => { byId(id).value = response[responseKeys[i]]; });
      savedPortableResponse = record.response;
      byId('status').textContent = 'Lectura recuperada del HTML. Puedes revisarla y guardar otra copia.';
      byId('receipt').textContent = 'SHA-256 de la lectura: ' + record.sha256;
    } else {
      byId('status').textContent = 'Archivo autónomo. Tu lectura se conserva al guardar una copia HTML.';
    }
    portableReady = true;
  } catch (error) {
    byId('status').textContent = 'No se pudo verificar la lectura guardada: ' + error.message + ' Conserva este archivo.';
  }
  byId('save').disabled = !portableReady;
}
byId('review-form').addEventListener('submit', async event => {
  event.preventDefault();
  if (!portableReady || !event.target.reportValidity()) return;
  if (['interpretation', 'evidence-input', 'limits'].some(id => !byId(id).value.trim())) {
    byId('status').textContent = 'Completa interpretación, fundamento y límites con texto.';
    return;
  }
  byId('save').disabled = true;
  try {
    const current = JSON.parse(responseBody());
    const previous = savedPortableResponse && JSON.parse(savedPortableResponse);
    const unchanged = previous && responseKeys.every(key => current[key] === previous[key]);
    const response = unchanged ? savedPortableResponse : JSON.stringify(current, null, 2) + '\n';
    const record = { response, sha256: await responseHash(response) };
    checkPortableResponse(record);
    const snapshot = document.documentElement.cloneNode(true);
    snapshot.querySelector('#portable-response').textContent = JSON.stringify(record).replaceAll('<', '\\u003c');
    // The restored page enables saving only after its embedded response is verified.
    const blob = new Blob(['<!doctype html>\n', snapshot.outerHTML], { type: 'text/html;charset=utf-8' });
    if (blob.size > 4 * 1024 * 1024) throw new Error('La copia supera 4 MiB.');
    const url = URL.createObjectURL(blob), link = node('a');
    link.href = url;
    link.download = packet.delivery_id + '-' + packet.stage + '-lectura.html';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    savedPortableResponse = response;
    byId('status').textContent = 'Copia HTML preparada. Comprueba la descarga y devuélveme ese archivo para revisar tu lectura.';
    byId('receipt').textContent = 'SHA-256 de la lectura: ' + record.sha256 + ' · La descarga no confirma recepción.';
  } catch (error) {
    byId('status').textContent = 'No se preparó la copia: ' + error.message + ' Conserva esta pestaña e inténtalo de nuevo.';
  } finally {
    byId('save').disabled = false;
  }
});
void restorePortableResponse();
