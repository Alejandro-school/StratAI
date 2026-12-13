// Isolated JavaScript/DOM simulation, expressly NOT a browser or visual test.
import assert from 'node:assert/strict';
import { createHash, webcrypto } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { Script, createContext } from 'node:vm';
import test from 'node:test';

const template = readFileSync(new URL('../ai_coach/datasets/templates/replay_review.html', import.meta.url), 'utf8');
const script = template.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
const compiled = new Script(script, { filename: 'replay_review.html:inline' });

async function run(packet, failSave = false) {
  const encoded = JSON.stringify(packet);
  assert.equal(packet.evidence.perception, 'calculated_not_actual_perception');
  assert.ok(!('bank' in packet.evidence) && !('source_t0' in packet));
  const downloads = [], nodes = new Map();
  class Element {
    constructor(tag) { this.tag = tag; this.children = []; this.attributes = {}; this.listeners = {}; this.value = ''; this.valid = true; }
    set textContent(value) { this.text = value; this.children = []; }
    get textContent() { return String(this.text ?? '') + this.children.map(n => n.textContent ?? '').join(''); }
    setAttribute(key, value) { this.attributes[key] = value; }
    append(...nodes) { this.children.push(...nodes); }
    replaceChildren(...nodes) { this.children = nodes; this.text = ''; }
    addEventListener(type, listener) { this.listeners[type] = listener; }
    reportValidity() { return this.valid; }
    click() { downloads.push({ filename: this.download, url: this.href }); }
  }
  const document = {
    getElementById(id) { if (!nodes.has(id)) nodes.set(id, new Element('div')); return nodes.get(id); },
    createElement(tag) { return new Element(tag); },
    createElementNS(namespace, tag) { assert.equal(namespace, 'http://www.w3.org/2000/svg'); return new Element(tag); },
  };
  document.getElementById('review-packet').textContent = encoded;
  const blobs = [];
  const sent = [];
  const context = createContext({ document, Blob, TextEncoder, crypto: webcrypto, reviewRequest: async (method, body) => {
    if (method === 'GET') return { receipt: null };
    sent.push(body);
    if (failSave === true) throw new Error('CONTROL: local service unreachable');
    return { receipt: { delivery_id: packet.delivery_id, stage: packet.stage,
      evidence_id: packet.evidence_id, original_sha256: failSave === 'wrong-receipt' ? 'a'.repeat(64) : createHash('sha256').update(body).digest('hex'), received_at: '2026-10-19T12:00:00Z' } };
  }, URL: { createObjectURL(blob) { blobs.push(blob); return 'blob:synthetic-control'; }, revokeObjectURL() {} }, setTimeout(callback) { callback(); } });
  compiled.runInContext(context, { timeout: 5000 });
  await Promise.resolve();
  const get = id => document.getElementById(id);
  assert.equal(get('sample').value, packet.evidence.samples.length - 1);
  assert.equal(get('next').disabled, true);
  get('sample').value = '0'; get('sample').listeners.input();
  assert.equal(get('back').disabled, true);
  if (packet.evidence.samples.length > 1) assert.ok(!get('killfeed').textContent.includes('P03'));
  get('search').value = 'no-such-fact-unique'; get('search').listeners.input();
  assert.match(get('facts').textContent, /Ningún hecho/);
  get('search').value = ''; get('search').listeners.input();
  const form = get('review-form'); form.valid = false;
  await form.listeners.submit({ preventDefault() {}, target: form });
  assert.equal(downloads.length, 0);
  form.valid = true;
  for (const id of ['interpretation', 'alternatives', 'evidence-input', 'limits']) get(id).value = 'CONTROL SINTÉTICO </script><img src=x onerror=alert(1)>';
  get('exposure').value = 'unknown'; get('minutes').value = '1';
  await form.listeners.submit({ preventDefault() {}, target: form });
  assert.equal(downloads.length, 0, 'normal saving never downloads a JSON');
  assert.equal(sent.length, 1);
  if (failSave) {
    assert.match(get('status').textContent, /No se confirmó/);
    await form.listeners.submit({ preventDefault() {}, target: form });
    assert.equal(sent[1], sent[0], 'retry preserves exact bytes and authored_at');
  } else {
    assert.match(get('status').textContent, /recepción confirmada/);
    assert.equal(get('save').disabled, true);
  }
  get('export').listeners.click();
  assert.equal(downloads.length, 1);
  assert.equal(downloads[0].filename, `${packet.delivery_id}-${packet.stage}-original.json`);
  if (failSave) assert.match(get('status').textContent, /no confirma la recepción/);
  if (packet.previous) assert.ok(get('previous').textContent.includes(packet.previous.response.interpretation));
  return { packet, nodes, blob: blobs[0], sent };
}

function fixture(stage) {
  const facts = [
    { id: 'S0:0', key: 'own_player', subject: 'P01', value: { x: 0, y: 0, alive: false }, seconds_in_window: -1, status: 'observed' },
    { id: 'S0:1', key: 'own_player', subject: 'P02', value: { x: 100, y: 0 }, seconds_in_window: -1, status: 'unknown' },
    { id: 'S0:2', key: 'enemy_contact', subject: 'P10', value: { position: { x: 0, y: 100, z: 0 } }, seconds_in_window: 0, status: 'estimated' },
    { id: 'S0:3', key: 'objective', subject: null, value: { state: 'dropped', x: 200, y: 300, position_status: 'observed' }, seconds_in_window: 0, status: 'observed' },
    { id: 'S0:4', key: 'utility_signal', subject: null, value: { utility_type: 'smoke', kind: 'projectile', state: 'last_observed', age_seconds: 8, points: [{ position: { x: 100, y: 200 } }], position_status: 'estimated_point' }, seconds_in_window: 0, status: 'estimated' },
  ];
  const kill = { id: 'E6', key: 'kill', subject: 'P03', seconds_in_window: 0.5, status: 'observed', value: { killer_id: '3', killer_team: 'CT', victim_id: '7', victim_team: 'T', weapon: 'Desert Eagle' } };
  return { delivery_id: 'review-synthetic', stage, evidence_id: '0'.repeat(64), radar: 'data:image/webp;base64,',
    evidence: { perception: 'calculated_not_actual_perception', samples: [{ seconds: 0, facts, events: [] }, { seconds: 1, facts, events: [kill] }], events: [kill] },
    previous: stage === 'T0' ? null : { sha256: '1'.repeat(64), response: { interpretation: '</script><img src=x onerror=alert(1)>', alternatives: '', evidence: 'CONTROL', limits: 'CONTROL' } } };
}

for (const stage of ['T0', 'T1']) test(`${stage}: history, search, validation and exact local response`, async () => {
  const result = await run(fixture(stage));
  const response = JSON.parse(await result.blob.text());
  assert.equal(response.stage, stage);
  assert.equal(response.interpretation, 'CONTROL SINTÉTICO </script><img src=x onerror=alert(1)>');
  if (stage === 'T1') assert.equal(response.prior_original_sha256, result.packet.previous.sha256);
});

test('map: protected contact position, death, unknown life and historical position', async () => {
  const result = await run(fixture('T0'));
  const groups = result.nodes.get('map').children[0].children.filter(n => n.tag === 'g');
  assert.ok(groups.some(n => n.attributes['data-life'] === 'dead'));
  assert.ok(groups.some(n => n.attributes['data-life'] === 'unknown'));
  assert.ok(groups.filter(n => ['dead','unknown','alive'].includes(n.attributes['data-life'])).every(n => n.attributes['data-position'] === 'historical'));
  assert.equal(groups.filter(n => n.attributes['data-life'] === 'contact').length, 1);
});

test('C4 and killfeed remain readable; old projectile points require explicit trails without invented smoke areas', async () => {
  const { nodes } = await run(fixture('T0'));
  const sample = nodes.get('sample'); sample.value = 1; sample.listeners.input();
  assert.match(nodes.get('objective-summary').textContent, /C4 en el suelo/);
  assert.match(nodes.get('killfeed').textContent, /P03 \(CT\) → P07 \(T\) · Desert Eagle/);
  assert.ok(!nodes.get('killfeed').textContent.includes('no disponible'),'no redundant origin disclaimer in the feed');
  assert.match(nodes.get('utility-summary').textContent, /Humo · proyectil · última observación · 8.00 s/);
  nodes.get('map-trails').checked=true;nodes.get('map-trails').listeners.change();
  const groups = nodes.get('map').children[0].children.filter(n => n.tag === 'g');
  assert.equal(groups.filter(n => n.attributes['data-kind'] === 'objective').length, 1);
  const utility = groups.find(n => n.attributes['data-kind'] === 'utility');
  assert.equal(utility.attributes['data-position'], 'historical');
  assert.ok(!utility.children.some(n => n.tag === 'circle'), 'no smoke footprint or radius is invented');
  sample.value = 0; sample.listeners.input();
  assert.ok(!nodes.get('killfeed').textContent.includes('P03'), 'no future killfeed at an earlier sample');
});

test('unconfirmed save keeps exact original for retries and optional export', async () => {
  const result = await run(fixture('T0'), true);
  assert.equal(await result.blob.text(), result.sent[0]);
});

test('receipt of another original cannot be acknowledged as this reading', async () => {
  await run(fixture('T0'), 'wrong-receipt');
});

test('unknown C4 is readable and has no fabricated map point or carrier', async () => {
  const packet = fixture('T0');
  for (const sample of packet.evidence.samples) sample.facts.find(f => f.key === 'objective').value = null;
  const { nodes } = await run(packet);
  assert.match(nodes.get('objective-summary').textContent, /Estado del C4: desconocido · posición no acreditada/);
  assert.ok(!nodes.get('map').children[0].children.some(n => n.attributes['data-kind'] === 'objective'));
});

test('carried C4 uses only the protected own carrier position and cites that fact', async () => {
  const packet = fixture('T0');
  for (const sample of packet.evidence.samples) {
    sample.facts.find(f => f.key === 'objective').value = {state:'carried',carrier_id:'1'};
    const carrier = sample.facts.find(f => f.subject === 'P01');
    carrier.value.alive = true;
    carrier.seconds_in_window = 0;
  }
  const { nodes } = await run(packet);
  assert.match(nodes.get('objective-summary').textContent,/C4 con P01 · posición sincrónica del portador \(observado, \+0 s; 0 s de antigüedad\) · S0:0/);
  const objective = nodes.get('map').children[0].children.find(n => n.attributes['data-kind'] === 'objective');
  assert.match(objective.textContent,/posición sincrónica del portador S0:0/);
});

test('an older carrier position does not place C4 there before its possession was known', async () => {
  const packet = fixture('T0');
  for (const sample of packet.evidence.samples) sample.facts.find(f => f.key === 'objective').value = {state:'carried',carrier_id:'1'};
  const { nodes } = await run(packet);
  assert.match(nodes.get('objective-summary').textContent,/C4 con P01 · posición no acreditada/);
  const groups = nodes.get('map').children[0].children;
  assert.ok(!groups.some(n => n.attributes['data-kind'] === 'objective'));
  assert.ok(groups.some(n => n.attributes['data-subject'] === 'P01'));
});

test('an estimated synchronous carrier point retains its status and dated uncertainty', async () => {
  const packet = fixture('T0');
  for (const sample of packet.evidence.samples) {
    sample.facts.find(f => f.key === 'objective').value = {state:'carried',carrier_id:'1'};
    const carrier = sample.facts.find(f => f.subject === 'P01');
    carrier.status = 'estimated'; carrier.seconds_in_window = 0;
  }
  const { nodes } = await run(packet);
  assert.match(nodes.get('objective-summary').textContent,/portador \(estimado, \+0 s; 0 s de antigüedad\)/);
  const marker = nodes.get('map').children[0].children.find(n => n.attributes['data-kind'] === 'objective');
  assert.equal(marker.attributes['data-position'],'historical');
  assert.match(marker.textContent,/C4 no observado directamente/);
});

test('real tracked smoke is drawn with its recorded radius and start, not replaced by a stale projectile signal', async () => {
  const packet = fixture('T0');
  const start = {id:'E5',key:'utility_start',subject:'P01',seconds_in_window:0,status:'observed',value:{tick:100,type:'utility_start',utility_type:'smoke',actor_id:'1',projectile_id:'4'}};
  for (const sample of packet.evidence.samples) {
    sample.events.push(start);
    sample.facts.push({id:'S0:8',key:'own_utility_tracking',seconds_in_window:sample.seconds,status:'simulated',value:{projectiles:[],active_effects:[{type:'smoke',projectile_id:'4',thrower_id:'1',start_tick:100,x:100,y:200,radius:144}]}});
  }
  const {nodes} = await run(packet);
  const smoke = nodes.get('map').children[0].children.find(n=>n.attributes['data-kind']==='active-effect');
  assert.ok(smoke,'the active tracked effect must be visible');
  assert.equal(smoke.children.find(n=>n.tag==='circle').attributes.r,'28.8');
  assert.match(nodes.get('utility-summary').textContent,/Humo activo/);
  assert.match(nodes.get('utility-summary').textContent,/inicio \+0 s/);
});

test('an observed end removes smoke immediately and displays the actual end without using a fixed18s timer', async () => {
  const packet = fixture('T0');
  const start = {id:'E5',key:'utility_start',seconds_in_window:0,status:'observed',value:{tick:100,type:'utility_start',utility_type:'smoke',projectile_id:'4'}};
  const end = {id:'E7',key:'utility_end',seconds_in_window:0.5,status:'observed',value:{tick:132,type:'utility_end',utility_type:'smoke',projectile_id:'4'}};
  for (const sample of packet.evidence.samples) {
    sample.events.push(start,...(sample.seconds>0?[end]:[]));
    sample.facts.push({id:'S0:8',key:'own_utility_tracking',status:'simulated',value:{projectiles:[],active_effects:[{type:'smoke',projectile_id:'4',start_tick:100,x:100,y:200,radius:144}]}});
  }
  const {nodes} = await run(packet);
  nodes.get('sample').value=1;nodes.get('sample').listeners.input();
  assert.ok(!nodes.get('map').children[0].children.some(n=>n.attributes['data-kind']==='active-effect'));
  assert.match(nodes.get('utility-summary').textContent,/fin \+0.5 s/);
  nodes.get('sample').value=0;nodes.get('sample').listeners.input();
  assert.ok(nodes.get('map').children[0].children.some(n=>n.attributes['data-kind']==='active-effect'),'later expiration never leaks into earlier sample');
});

test('a still active native smoke snapshot survives beyond a nominal duration when no end is recorded', async () => {
  const packet = fixture('T0');
  for(const sample of packet.evidence.samples){
    sample.seconds+=25;
    sample.events.push({id:'E5',key:'utility_start',seconds_in_window:0,status:'observed',value:{tick:100,type:'utility_start',utility_type:'smoke',projectile_id:'4'}});
    sample.facts.push({id:'S0:8',key:'own_utility_tracking',status:'simulated',value:{projectiles:[],active_effects:[{type:'smoke',projectile_id:'4',start_tick:100,x:100,y:200,radius:144}]}});
  }
  const {nodes}=await run(packet);
  assert.ok(nodes.get('map').children[0].children.some(n=>n.attributes['data-kind']==='active-effect'));
});

test('native kill point appears only with the exact available kill and remains explicitly historical', async () => {
  const packet=fixture('T0'),kill=packet.evidence.events[0];
  kill.value.tick=132;kill.value.source={reference:'combat-r002-e000203-5'};
  packet.map_review={origins:[{event_reference:kill.value.source.reference,tick:132,killer_id:'3',victim_id:'7',x:200,y:400}]};
  const {nodes}=await run(packet);
  const origins=()=>nodes.get('map').children[0].children.filter(n=>n.attributes['data-kind']==='native-kill-origin');
  assert.equal(origins().length,0,'no future position at earlier sample');
  nodes.get('sample').value=1;nodes.get('sample').listeners.input();
  assert.equal(origins().length,1);
  assert.match(origins()[0].textContent,/según demo.*0.50 s de antigüedad/);
  assert.match(nodes.get('killfeed').textContent,/P03.*P07.*Desert Eagle/);
});

test('map is quiet by default and source details are available by pointer and keyboard', async()=>{
  const packet=fixture('T0'),kill=packet.evidence.events[0];
  kill.value.tick=132;kill.value.source={reference:'combat-r002-e000203-5'};
  packet.map_review={origins:[{event_reference:kill.value.source.reference,tick:132,killer_id:'3',victim_id:'7',x:200,y:400}]};
  const {nodes}=await run(packet);
  nodes.get('sample').value=1;nodes.get('sample').listeners.input();
  const groups=nodes.get('map').children[0].children;
  const origin=groups.find(n=>n.attributes['data-kind']==='native-kill-origin');
  assert.equal(origin.children.filter(n=>n.tag==='text').length,0,'no E6/tirador text on the map');
  assert.equal(origin.attributes.role,'button');assert.equal(origin.attributes.tabindex,'0');
  origin.listeners.click();assert.match(nodes.get('map-selection').textContent,/Disparo|Tirador/);
  origin.listeners.keydown({key:'Enter',preventDefault(){}});
  assert.match(nodes.get('map-selection').textContent,/0.5 s|0.50 s/);
  assert.ok(!groups.some(n=>n.attributes['data-kind']==='utility'),'old utility trails are not current map state');
});

test('admitted sound source is drawn from delivered facts only, without native actor identity or future position',async()=>{
  const packet=fixture('T0');packet.evidence.available_knowledge_model='own_actions_and_admitted_sound_origins@1';
  const sound={id:'S1:8',key:'sound_signal',seconds_in_window:0.5,status:'estimated',value:{kind:'gunshot',source_side:'CT',
    observation_tick:132,age_seconds:0.5,source_position:{x:200,y:400,z:10},position_basis:'native_sound_origin_under_calculated_reception',
    source:{emission_reference:'sound-emission:1'}}};
  packet.evidence.samples[1].facts=[...packet.evidence.samples[1].facts,sound];
  packet.evidence.samples.push({seconds:3,facts:[...packet.evidence.samples[1].facts.filter(f=>f!==sound),{...sound,value:{...sound.value,age_seconds:2.5}}],events:packet.evidence.samples[1].events});
  const {nodes}=await run(packet);
  const markers=()=>nodes.get('map').children[0].children.filter(n=>n.attributes['data-kind']==='sound-origin');
  assert.equal(markers().length,0);
  nodes.get('sample').value=1;nodes.get('sample').listeners.input();
  assert.equal(markers().length,1);assert.equal(markers()[0].children.filter(n=>n.tag==='text').length,0);
  markers()[0].listeners.click();assert.match(nodes.get('map-selection').textContent,/sonid|Disparo/i);
  nodes.get('sample').value=0;nodes.get('sample').listeners.input();
  assert.match(nodes.get('map-selection').textContent,/Selecciona un punto/,'rewinding clears later selected facts');
  nodes.get('sample').value=2;nodes.get('sample').listeners.input();assert.equal(markers().length,0,'display expiry never moves the point');
  nodes.get('map-trails').checked=true;nodes.get('map-trails').listeners.change();
  assert.equal(markers().length,1,'historical dated sound remains inspectable on demand');
});

test('IC100 renders the actual dated actor rather than the sound origin, deduplicates receivers and rewinds',async()=>{
  const packet=fixture('T0');packet.evidence.available_knowledge_model='available_player_team_knowledge@1';
  const value={kind:'footstep',source_side:'CT',observation_tick:132,age_seconds:0.5,
    source_position:{x:200,y:400,z:10},position_basis:'native_sound_origin_under_calculated_reception',
    emitter_location:{status:'located',contact_id:'audible-contact:1',position:{x:100,y:100,z:50}},source:{emission_reference:'sound-emission:1'}};
  packet.evidence.samples[1].facts=[...packet.evidence.samples[1].facts,{id:'sound-a',key:'sound_signal',value},{id:'sound-b',key:'sound_signal',value:{...value,observer_id:'2'}}];
  const {nodes}=await run(packet);nodes.get('sample').value=1;nodes.get('sample').listeners.input();
  const groups=nodes.get('map').children[0].children.filter(n=>n.attributes['data-kind']==='sound-emitter');
  assert.equal(groups.length,1);assert.equal(Number(groups[0].children.at(-1).attributes.cx),(100+3230)/5);
  assert.equal(groups[0].children.filter(n=>n.tag==='text').length,0);
  groups[0].listeners.keydown({key:'Enter',preventDefault(){}});
  assert.match(nodes.get('map-selection').textContent,/Posición real del jugador/);
  nodes.get('sample').value=0;nodes.get('sample').listeners.input();
  assert.equal(nodes.get('map').children[0].children.filter(n=>n.attributes['data-kind']==='sound-emitter').length,0);
  assert.match(nodes.get('map-selection').textContent,/Selecciona un punto/);
});

test('available knowledge never renders an unqualified legacy kill-only origin',async()=>{
  const packet=fixture('T0'),kill=packet.evidence.events[0];
  packet.evidence.available_knowledge_model='own_actions_and_admitted_sound_origins@1';
  kill.value.tick=132;kill.value.source={reference:'combat-r002-e000203-5'};
  packet.map_review={origins:[{event_reference:kill.value.source.reference,tick:132,killer_id:'3',victim_id:'7',x:200,y:400}]};
  const {nodes}=await run(packet);nodes.get('sample').value=1;nodes.get('sample').listeners.input();
  assert.equal(nodes.get('map').children[0].children.filter(n=>n.attributes['data-kind']==='native-kill-origin').length,0);
});

test('sound markers name their delivered category, including located footsteps, without inventing grenade bounces',async()=>{
  const cases=[['footstep','Pasos',true],['gunshot','Disparo',true],['grenade','Sonido de granada',false],['knife','Sonido de cuchillo',false],['world','Sonido del entorno',false],['unknown','Sonido de tipo no especificado',false]];
  for(const [kind,label,located] of cases){
    const packet=fixture('T0');packet.evidence.available_knowledge_model='available_player_team_knowledge@1';
    const value={kind,source_side:'CT',observation_tick:132,age_seconds:0.5,source_position:{x:200,y:400,z:10},
      position_basis:'native_sound_origin_under_calculated_reception',source:{emission_reference:'sound-emission:1'}};
    if(located)value.emitter_location={status:'located',contact_id:'audible-contact:1',position:{x:100,y:100,z:50}};
    packet.evidence.samples[1].facts=[...packet.evidence.samples[1].facts,{id:'sound-category',key:'sound_signal',value}];
    const {nodes}=await run(packet);nodes.get('sample').value=1;nodes.get('sample').listeners.input();
    const marker=nodes.get('map').children[0].children.find(n=>n.attributes['data-kind']===(located?'sound-emitter':'sound-origin'));
    assert.ok(marker.attributes['aria-label'].startsWith(label+' · '),kind);
    marker.listeners.keydown({key:'Enter',preventDefault(){}});
    const text=nodes.get('map-selection').textContent;
    assert.ok(text.startsWith(label+' · '),kind);assert.match(text,/hace 0.50 s/);
    assert.equal(/rebote|rebotando/i.test(text),false,'category alone does not identify a bounce');
    assert.equal(/Posición real del jugador/.test(text),located);
  }
});

test('transport uses only fixed same-origin routes and does not accept redirect or store browser notes', async () => {
  const source = readFileSync(new URL('../ai_coach/datasets/templates/replay_review_save.js', import.meta.url), 'utf8');
  const calls = [];
  const context = createContext({ AbortSignal, fetch: async (url, options) => {
    calls.push({ url, options }); return { ok: true, json: async () => ({ receipt: null }) };
  } });
  new Script(source).runInContext(context);
  await new Script('reviewRequest("POST", "exact original")').runInContext(context);
  assert.equal(calls[0].url, './original');
  assert.equal(calls[0].options.body, 'exact original');
  assert.equal(calls[0].options.redirect, 'error');
  assert.equal(calls[0].options.credentials, 'omit');
  assert.ok(!/localStorage|sessionStorage/.test(source));
});
