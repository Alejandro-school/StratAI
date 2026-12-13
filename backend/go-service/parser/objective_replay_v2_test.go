package parser

import (
	"testing"

	"cs2-demo-service/models"
	"cs2-demo-service/pkg/objective"
)

func TestObjectiveV2ReconcilesLifecycleAndUnavailableCoordinates(t *testing.T) {
	first := objective.Event{
		ID: "start", Sequence: 11, Round: 1, Tick: 30, Type: objective.EventPlantStart,
		Actor: objective.Actor{SteamID: 1, Side: "T"}, Site: "A", Source: objective.SourceDemoinfocsEvent,
		StateAfter: objective.StatePlanting, PhaseAfter: objective.PhasePlanting,
		Position: objective.ObservedPosition(1094, 1902, 100, objective.SourceDemoinfocsEvent),
	}
	second := first
	second.ID, second.Sequence, second.Type = "plant", 12, objective.EventPlant
	second.StateAfter, second.PhaseAfter = objective.StatePlanted, objective.PhasePlanted
	ledger := []objective.Event{first, second}
	m1 := models.ReplayEvent{
		ID: "start", SourceEventIDs: []string{"start"}, Type: "bomb_plant_start", Tick: 30, AvailabilityTick: 30,
		ObjectiveSequence: 11, PlayerID: 1, PlayerTeam: "T", Site: "A", Source: objective.SourceDemoinfocsEvent,
		ObjectiveState: objective.StatePlanting, ObjectivePhase: objective.PhasePlanting,
		PositionStatus: "unavailable", PositionSource: "actor_event_not_object_position",
	}
	m2 := m1
	m2.ID, m2.SourceEventIDs, m2.Type, m2.ObjectiveSequence = "plant", []string{"plant"}, "bomb_plant", 12
	m2.ObjectiveState, m2.ObjectivePhase = objective.StatePlanted, objective.PhasePlanted

	for _, tc := range []struct {
		name   string
		change func([]models.ReplayEvent) []models.ReplayEvent
		valid  bool
	}{
		{"coherent", func(ms []models.ReplayEvent) []models.ReplayEvent { return ms }, true},
		{"all missing", func(ms []models.ReplayEvent) []models.ReplayEvent { return nil }, false},
		{"lost non-terminal", func(ms []models.ReplayEvent) []models.ReplayEvent { return ms[1:] }, false},
		{"duplicate", func(ms []models.ReplayEvent) []models.ReplayEvent { return append(ms, ms[0]) }, false},
		{"wrong same-tick order", func(ms []models.ReplayEvent) []models.ReplayEvent { return []models.ReplayEvent{ms[1], ms[0]} }, false},
		{"coordinate from actor", func(ms []models.ReplayEvent) []models.ReplayEvent { ms[1].X = first.Position.X; return ms }, false},
		{"false native position", func(ms []models.ReplayEvent) []models.ReplayEvent { ms[1].PositionStatus = "observed"; return ms }, false},
		{"provenance", func(ms []models.ReplayEvent) []models.ReplayEvent {
			ms[1].SourceEventIDs = []string{"wrong"}
			return ms
		}, false},
		{"future availability", func(ms []models.ReplayEvent) []models.ReplayEvent { ms[1].AvailabilityTick++; return ms }, false},
		{"wrong team", func(ms []models.ReplayEvent) []models.ReplayEvent { ms[1].PlayerTeam = "CT"; return ms }, false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			replay := &models.ReplayData{Rounds: []models.ReplayRound{{Round: 1,
				Frames: []models.ReplayFrame{{Bomb: &models.ReplayBombState{SchemaID: "stratai.replay_objective@2"}}},
				Events: tc.change([]models.ReplayEvent{m1, m2}),
			}}}
			var stats objectiveQualityStats
			assessObjectiveReplayProjection(replay, ledger, &stats)
			if (stats.replayEventMismatches == 0) != tc.valid {
				t.Fatalf("mismatches = %d, details = %v", stats.replayEventMismatches, stats.failureDetails)
			}
		})
	}
}
