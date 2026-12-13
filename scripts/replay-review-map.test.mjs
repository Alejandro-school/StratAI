import assert from 'node:assert/strict';
import test from 'node:test';
import { buildReviewMap } from './replay-review-map.mjs';
import { normalizeRound, normalizeReplayEvent } from '../frontend/src/features/replay2d/domain/replayModel.js';

function fixture() {
  const event = {id:'combat-r002-e000203', source_event_ids:['r002-e000203'], type:'kill', tick:11773, killer_id:'3', victim_id:'7', killer_x:0, killer_y:40};
  const packet = {schema_id:'stratai.replay_context_input@9',start_tick:11267,cut_tick:12227,tick_rate:64,
    views:[{round:2,events:[{...event,source:{kind:'demo_kill_event',reference:event.id+'-0'}}]}]};
  const witness = {format:'stratai.b4b_private_round_witness@1',not_a_model_input:true,
    metadata:{tick_rate:64},round:{round:2,events:[event]}};
  return {packet,witness,event};
}
const build = ({packet,witness}) => buildReviewMap(packet,witness,'a'.repeat(64),'b'.repeat(64));

test('exact native kill binding preserves explicit zero and leaves inputs unchanged', () => {
  const input=fixture(), before=JSON.stringify(input), result=build(input);
  assert.equal(result.map_review.origins[0].x,0);
  assert.equal(result.map_review.origins[0].y,40);
  assert.deepEqual(result.abstentions,[]);
  assert.equal(JSON.stringify(input),before);
});
test('public reference must match actual normalization, not raw ID or an invented suffix', () => {
  for(const suffix of ['', '-1', '-0-0']){
    const input=fixture();input.packet.views[0].events[0].source.reference=input.event.id+suffix;
    assert.deepEqual(build(input).map_review.origins,[]);
  }
});
test('double normalization preserves the exact first-normalized reference and rejects another index', () => {
  const input=fixture(), raw=input.witness.round.events[0];
  input.witness.round.events=Array.from({length:5},(_,i)=>({id:'action-'+i,type:i===0?'player_hurt':'weapon_fire',tick:11760+i})).concat(raw);
  const first=normalizeRound(input.witness.round);
  const twice=first.events.map(normalizeReplayEvent);
  const kill=twice.find(e=>e.type==='kill');
  assert.equal(kill.sourceId,raw.id+'-5');
  assert.equal(kill.id,raw.id+'-5-5');
  input.packet.views[0].events[0].source.reference=kill.sourceId;
  assert.equal(build(input).map_review.origins.length,1);
  input.packet.views[0].events[0].source.reference=raw.id+'-4';
  assert.deepEqual(build(input).map_review.origins,[]);
});
for (const kind of ['missing-axis','string-axis','nonfinite-axis','duplicate','wrong-tick','wrong-actor','wrong-victim','future','future-availability','wrong-id','missing-provenance','duplicate-provenance','conflicting-provenance','wrong-source-kind']) {
  test(`native origin abstains on ${kind} without nearby-event fallback`, () => {
    const input=fixture(), row=input.witness.round.events[0];
    if(kind==='missing-axis')delete row.killer_x;
    if(kind==='string-axis')row.killer_x='12';
    if(kind==='nonfinite-axis')row.killer_x=NaN;
    if(kind==='duplicate')input.witness.round.events.push({...row});
    if(kind==='wrong-tick')row.tick++;
    if(kind==='wrong-actor')row.killer_id='4';
    if(kind==='wrong-victim')row.victim_id='8';
    if(kind==='future')row.tick=12228;
    if(kind==='future-availability')row.availability_tick=12228;
    if(kind==='wrong-id')row.id+='x';
    if(kind==='missing-provenance')delete row.source_event_ids;
    if(kind==='duplicate-provenance')row.source_event_ids.push(row.source_event_ids[0]);
    if(kind==='conflicting-provenance')row.source_event_ids=['r002-e000999'];
    if(kind==='wrong-source-kind')input.packet.views[0].events[0].source.kind='unknown';
    const result=build(input);
    assert.deepEqual(result.map_review.origins,[]);
    assert.equal(result.abstentions.length,1);
  });
}
