/** Native combat positions for human map annotation only, never model evidence. */
import assert from 'node:assert/strict';
import { rawPrefix } from './replay-development.mjs';
import { normalizeRound } from '../frontend/src/features/replay2d/domain/replayModel.js';

export function buildReviewMap(packet, witness, inputHash, witnessHash) {
  assert.equal(witness.format, 'stratai.b4b_private_round_witness@1');
  assert.equal(witness.not_a_model_input, true);
  assert.equal(packet.schema_id, 'stratai.replay_context_input@9');
  assert.equal(witness.round.round, packet.views.at(-1).round);
  assert.equal(witness.metadata.tick_rate, packet.tick_rate);
  assert.ok([inputHash, witnessHash].every(hash => /^[a-f0-9]{64}$/.test(hash)));
  // The witness includes later private data. Cut before any event selection.
  const prefix = rawPrefix(witness.round, packet.cut_tick);
  // projectRound normalizes once, then the team projector normalizes events
  // again. Its public source.reference is the FIRST normalized event.id.
  // Reuse that transformation; never guess by stripping an ID suffix.
  const normalized = normalizeRound(prefix);
  const origins = [], abstentions = [];
  for (const event of packet.views.at(-1).events.filter(e => e.type === 'kill')) {
    const reference = event.source?.reference;
    const matches = normalized.events.filter(row => row.type === 'kill' && row.id === reference);
    const native = matches[0];
    const localIDs = native?.source_event_ids;
    const rawMatches = (prefix.events || []).filter(row => row.id === native?.sourceId);
    const raw = rawMatches[0];
    const bound = event.source?.kind === 'demo_kill_event' && matches.length === 1
      && Array.isArray(localIDs) && localIDs.length === 1 && typeof localIDs[0] === 'string'
      && localIDs[0].length > 0 && rawMatches.length === 1
      && raw.type === 'kill' && native.sourceId === `combat-${localIDs[0]}` && raw.tick === event.tick
      && String(native.killer_id) === event.killer_id && String(native.victim_id) === event.victim_id;
    if (!bound || !['killer_x', 'killer_y'].every(key => Object.hasOwn(raw, key) && Number.isFinite(raw[key]))) {
      abstentions.push({event_reference: reference, reason: bound ? 'native_coordinates_missing' : 'native_binding_not_unique'});
      continue;
    }
    origins.push({event_reference: reference, tick: event.tick, killer_id: event.killer_id,
      victim_id: event.victim_id, x: raw.killer_x, y: raw.killer_y});
  }
  return {map_review: {schema_id: 'stratai.replay_review_map@1', input_sha256: inputHash,
    native_witness_sha256: witnessHash, round: prefix.round, start_tick: packet.start_tick,
    cut_tick: packet.cut_tick, tick_rate: packet.tick_rate, origins}, abstentions};
}
