import { afterEach, describe, expect, it, vi } from 'vitest';
import { normalizeRound } from './replayModel';
import { createTeamReplayProjector } from './teamReplayProjection';
import * as information from './replayInformation';
import * as utility from './replayUtilityInformation';
import * as sound from './replaySoundInformation';
import soundCatalog from '../../../../../backend/go-service/pkg/sound/cs2_profiles.json';

const options = { information: true, utilityInformation: true, soundInformation: true,
  availableKnowledge: true, completeHistory: true };
const source = { map_name: 'de_mirage', tick_rate: 64 };
const contact = (observer, x) => ({ observer_id: observer, observer_side: 'T',
  subject_id: '6', subject_side: 'CT', x, y: 20, z: 0 });
const sample = (tick, contacts) => ({ tick, availability_tick: tick, status: 'calculated', contacts });

function fixture() {
  return { round: 1, start_tick: 100, end_tick: 112,
    frames: [100, 104, 108, 112].map(tick => ({ tick,
      players: [['1', 'T'], ['2', 'T'], ['6', 'CT']].map(([steam_id, team]) => ({
        steam_id, team, alive: true, x: tick, y: 0, z: 0, health: 100, armor: 0,
        weapon: 'AK-47', weapons: ['AK-47'],
      })), projectiles: [], active_effects: [],
      round_context: { schema_id: 'stratai.replay_round_context@2', phase: 'unknown',
        round: 1, tick, availability_tick: tick, freeze_end_tick: 100, end_tick: null,
        clock_status: 'unavailable', pause_state: 'unknown', clock_evidence: {} },
    })), events: [], event_context: { schema_id: 'stratai.replay_events@1', events: [] },
    calculated_vision: { schema_id: 'stratai.calculated_vision@2',
      producer: 'go.reaction.world_occlusion_v2', sample_stride_ticks: 4,
      samples: [sample(104, [contact('1', 100), contact('2', 100)]), sample(112, [contact('1', 300)])] },
  };
}

const projector = (raw, settings = options) => createTeamReplayProjector(
  normalizeRound(structuredClone(raw)), 'T', null, source, 'calculated', settings,
);

function utilityConflict() {
  const raw = fixture();
  raw.utility_vision = { schema_id: 'stratai.calculated_utility_vision@1',
    producer: 'go.replay.utility_point_occlusion_v1', observations: [104, 108].map(tick => ({
      id: `utility:${tick}`, object_id: 'projectile:1', kind: 'launch', observer_id: '1',
      observer_side: 'T', tick, availability_tick: tick, utility_type: 'smoke',
      type_status: 'estimated_native_type_proxy', eye_source: 'native_eye_position',
      source: 'demoinfocs_event:GrenadeProjectileThrow', position_basis: 'native_projectile_position',
      x: 10, y: 20, z: 30,
    })) };
  return raw;
}

function populatedFixture() {
  const raw = fixture();
  const action = (id, type, tick, extra) => ({ id, type, tick, availability_tick: tick,
    actor_id: '1', actor_team: 'T', x: 10, y: 20, z: 0, ...extra });
  raw.event_context.events = [
    action('own-throw', 'grenade_throw', 101, { projectile_id: '31', utility_type: 'smoke',
      source: 'demoinfocs_event:GrenadeProjectileThrow' }),
    action('own-fire', 'weapon_fire', 103, { weapon: 'AK-47', source: 'demoinfocs_event:WeaponFire' }),
    action('own-effect', 'utility_start', 108, { projectile_id: '31', utility_type: 'smoke',
      source: 'demoinfocs_event:SmokeStart' }),
  ];
  raw.frames[1].projectiles = [{ id: '31', type: 'smoke', thrower_id: '1',
    x: 700, y: 800, z: 3, trajectory: [10, 20, 700, 800] }];
  for (const frame of raw.frames.slice(2)) frame.active_effects = [{ type: 'smoke',
    start_tick: 108, projectile_id: '31', thrower_id: '1', x: 700, y: 800, z: 3, radius: 144 }];
  raw.utility_vision = structuredClone(utilityConflict().utility_vision);
  for (const row of raw.utility_vision.observations) {
    row.kind = 'projectile'; row.source = 'demoinfocs_state:GrenadeProjectiles';
  }
  // The linked own projectile/effect has no visual observation. Its state must
  // remain available through own tracking, independently of the utility ledger.
  const profile = soundCatalog.events.find(row => row.event === 'Base.Footstep');
  raw.sound_information = { schema_id: 'stratai.calculated_sound_information@1',
    producer: 'go.replay.native_sound_profile_3d_v1', catalog_id: soundCatalog.catalog_id,
    catalog_sha256: sound.SOUND_CATALOG_SHA256,
    emissions: [100, 108].map(tick => ({ id: `sound-emission:${tick}`, tick, availability_tick: tick,
      profile: profile.event, family: profile.family, source: 'net.CMsgSosStartSoundEvent',
      position_source: 'native_sos_public.position', native_sound_hash: profile.hash,
      native_position: { X: 0, Y: 0, Z: 100 }, emitter_id: '6', emitter_side: 'CT',
      radius_units: profile.radius_units, radius_basis: profile.radius_basis,
      native_observers: [
        { player_id: '1', side: 'T', alive: true, native_position: { X: 0, Y: 0, Z: 0 } },
        { player_id: '6', side: 'CT', alive: true, native_position: { X: 20, Y: 30, Z: 110 } },
      ],
    })), observations: [100, 108].map(tick => ({ id: `sound-observation:${tick}`,
      emission_id: `sound-emission:${tick}`, observer_id: '1', observer_side: 'T',
      tick, availability_tick: tick, distance_3d_units: 100, status: 'estimated_possible_reception' })),
  };
  return raw;
}

function watchProjection(module, name) {
  const original = module[name];
  const cuts = [];
  vi.spyOn(module, name).mockImplementation((...args) => {
    const project = original(...args);
    return (...values) => { cuts.push(values[0]); return project(...values); };
  });
  return cuts;
}

afterEach(() => vi.restoreAllMocks());

describe('complete historical frame reconstruction', () => {
  it('prepares an Anubis cut with the last seen CT, own actions and no invented incoming-flash observer', () => {
    const raw = populatedFixture();
    delete raw.utility_vision;
    delete raw.sound_information;
    raw.event_context.events.push({ id: 'hidden-ct-flash', type: 'grenade_throw', tick: 102,
      availability_tick: 102, actor_id: '6', actor_team: 'CT', projectile_id: 'secret-projectile',
      utility_type: 'flash', source: 'demoinfocs_event:GrenadeProjectileThrow', x: 7890, y: 7654, z: 30 });
    for (const frame of raw.frames) {
      // These coordinates map to Apartments on Mirage. They carry no such label on Anubis.
      Object.assign(frame.players[0], { x: -1500, y: 750, z: 0, place: { zone: 'FORGED' } });
    }
    raw.frames[2].players[0].last_nav_area = {name: 'Canal', source: 'canonical.player_states',
      observation_tick: 106, availability_tick: 107};
    const at = (data, tick) => createTeamReplayProjector(normalizeRound(structuredClone(data)), 'T',
      null, { map_name: 'de_anubis', tick_rate: 64 }, 'calculated', options)(tick);
    const cut = at(raw, 108);
    expect(cut).toMatchObject({ schema_id: 'stratai.team_replay_projection@14',
      history_policy: 'all_admitted_observations', availability_tick: 108 });
    expect(cut.frames.map(frame => frame.tick)).toEqual([100, 104, 108]);
    expect(cut.information.observations).toHaveLength(2);
    expect(cut.information.observations.map(row => [row.observer_id, row.subject_id, row.observation_tick,
      row.availability_tick])).toEqual([['1', '6', 104, 104], ['2', '6', 104, 104]]);
    expect(cut.frame.players.every(player => player.team === 'T')).toBe(true);
    expect(cut.frame.last_seen_markers).toEqual([expect.objectContaining({ subject_id: '6',
      observation_tick: 104, age_ticks: 4, current_position_status: 'unknown' })]);
    expect(cut.events.map(event => event.id)).toEqual(expect.arrayContaining(['own-throw', 'own-fire']));
    expect(cut.utility_information).toMatchObject({source_status: 'unavailable', observations: []});
    expect(cut.sound_information).toMatchObject({source_status: 'unavailable', observations: []});
    expect(cut.frame.players[0].last_nav_area).toEqual(raw.frames[2].players[0].last_nav_area);
    const serialized = JSON.stringify(cut);
    expect(serialized).not.toContain('FORGED');
    expect(serialized).not.toContain('Apartments');
    expect(serialized).not.toContain('de_mirage');
    expect(serialized).not.toContain('hidden-ct-flash');
    expect(serialized).not.toContain('secret-projectile');

    const changed = structuredClone(raw);
    changed.frames[2].players[2].x = 99999;
    changed.calculated_vision.samples[1].contacts[0].x = 29999;
    expect(at(changed, 108)).toEqual(cut);
  });

  it('dates flash effects to the affected players and excludes the hidden thrower and later own state', () => {
    const raw = fixture();
    const flash = (victim_id, victim_team, tick, id) => ({ id, type: 'player_flashed',
      tick, availability_tick: tick, victim_id, victim_team, source: 'player_flashed',
      actor_id: '6', actor_team: 'CT', projectile_id: 'unseen-projectile', x: 90001, y: 90002,
      blind_duration: 3.2 });
    raw.event_context.events = [flash('2', 'T', 103, 'teammate-flashed'),
      flash('6', 'CT', 106, 'enemy-flashed'),
      { ...flash('1', 'T', 106, 'self-flashed'), availability_tick: 108 }];
    raw.frames[1].players[0].blind_state = {is_blind: false, observation_tick: 104,
      availability_tick: 104, source: 'replay_player_state'};
    raw.frames[2].players[0].blind_state = {is_blind: true, observation_tick: 108,
      availability_tick: 108, source: 'replay_player_state', attacker_name: 'forged-secret'};
    raw.frames[2].players[1].blind_state = {is_blind: false, observation_tick: 112,
      availability_tick: 112, source: 'replay_player_state'};
    const project = createTeamReplayProjector(normalizeRound(raw), 'T', null,
      { map_name: 'de_anubis', tick_rate: 64 }, 'calculated', options);
    const earlier = project(104);
    expect(earlier.events.map(row => row.id)).toEqual(['teammate-flashed']);
    expect(earlier.frame.players[0].blind_state).toEqual(raw.frames[1].players[0].blind_state);
    expect(project(107).events.map(row => row.id)).toEqual(['teammate-flashed']);
    const cut = project(108);
    const events = cut.events.filter(row => row.type === 'player_flashed');
    expect(events.map(row => [row.victim_id, row.tick, row.availability_tick]))
      .toEqual([['2', 103, 103], ['1', 106, 108]]);
    for (const event of events) {
      for (const hidden of ['actor_id', 'actor_team', 'projectile_id', 'x', 'y', 'blind_duration']) {
        expect(event).not.toHaveProperty(hidden);
      }
    }
    const snapshot = cut.frame.players.find(player => player.steam_id === '1');
    expect(snapshot.blind_state).toEqual({is_blind: true, observation_tick: 108,
      availability_tick: 108, source: 'replay_player_state'});
    expect(cut.frames.at(-1).players[0].blind_state).toEqual(snapshot.blind_state);
    expect(cut.frame.players.find(player => player.steam_id === '2').blind_state).toBeUndefined();
    expect(JSON.stringify(cut)).not.toContain('forged-secret');
  });

  it('computes utility and sound once at the cut while preserving historical visual validation', () => {
    const visualCuts = watchProjection(information, 'createReplayInformationProjector');
    const utilityCuts = watchProjection(utility, 'createReplayUtilityInformationProjector');
    const soundCuts = watchProjection(sound, 'createReplaySoundInformationProjector');
    const result = projector(populatedFixture())(112);
    expect(result.frames).toHaveLength(4);
    expect(result.utility_information.observations).toHaveLength(2);
    expect(result.sound_information.observations).toHaveLength(2);
    expect({ visualCuts, utilityCuts, soundCuts }).toEqual({
      visualCuts: [112, 100, 104, 108, 112], utilityCuts: [112], soundCuts: [112],
    });
  });

  it('retains every historical frame field from the complete channel projector at its own cut', () => {
    const raw = populatedFixture();
    const complete = projector(raw)(112);
    const single = projector(raw, { ...options, completeHistory: false });
    expect(complete.schema_id).toBe('stratai.team_replay_projection@14');
    for (const history of complete.frames) {
      const full = single(history.tick).frame;
      const retained = Object.fromEntries(['tick', 'time_remaining', 'players', 'projectiles',
        'active_effects', 'shots', 'bomb', 'round_context'].map(key => [key, full[key]]));
      expect(history).toEqual(retained);
    }
    expect(complete.frames.map(frame => frame.players[0].x)).toEqual([100, 104, 108, 112]);
    expect(complete.frames[1].projectiles[0]).toMatchObject({ id: '31', x: 700,
      knowledge: 'simulated_team_utility_tracking' });
    expect(complete.frames[1].shots.map(row => row.id)).toEqual(['own-fire']);
    expect(complete.frames[2].active_effects[0]).toMatchObject({ type: 'smoke', x: 700, y: 800 });
    expect(complete.sound_information.observations.map(row => row.observation_tick)).toEqual([100, 108]);
    expect(complete.sound_information.observations[0].emitter_location.position).toEqual({ x: 20, y: 30, z: 110 });
  });

  it.each(['later contact', 'later subject death'])(
    'rejects an old simultaneous visual conflict masked by a %s', mask => {
      const raw = fixture();
      raw.calculated_vision.samples[0].contacts[1].x = 200;
      if (mask === 'later subject death') {
        raw.events.push({ id: 'death:6', type: 'kill', tick: 106, victim_id: '6', victim_team: 'CT' });
        for (const frame of raw.frames.filter(frame => frame.tick >= 106)) {
          Object.assign(frame.players[2], { alive: false, health: 0 });
        }
      }
      // The final cut alone is coherent. The historical validator must still run.
      expect(() => projector(raw, { ...options, completeHistory: false })(112)).not.toThrow();
      expect(() => projector(raw)(112)).toThrow('Conflicting simultaneous contact positions');
    },
  );

  it('ignores a future visual conflict before its availability and rejects it when reached', () => {
    const raw = fixture();
    raw.calculated_vision.samples[1].contacts.push(contact('2', 400));
    expect(projector(raw)(108)).toEqual(projector(fixture())(108));
    expect(() => projector(raw)(112)).toThrow('Conflicting simultaneous contact positions');
  });

  it('still rejects a utility launch conflict in the accumulated top-level history', () => {
    expect(() => projector(utilityConflict())(112)).toThrow('Conflicting observable launch');
  });

  it('does not let a future utility conflict alter an earlier cut', () => {
    const raw = utilityConflict();
    const prefix = structuredClone(raw);
    prefix.utility_vision.observations.pop();
    expect(projector(raw)(104)).toEqual(projector(prefix)(104));
    expect(() => projector(raw)(108)).toThrow('Conflicting observable launch');
  });
});
