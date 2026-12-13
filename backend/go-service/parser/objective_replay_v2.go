package parser

import (
	"strings"

	"cs2-demo-service/models"
	"cs2-demo-service/pkg/objective"
)

// Replay schema 5 has both the historical terminal markers and the C4
// extension. A frame declaring @2 identifies it even when markers are missing.
func usesCausalObjectiveReplay(replay *models.ReplayData) bool {
	if replay == nil {
		return false
	}
	for _, round := range replay.Rounds {
		for _, frame := range round.Frames {
			if frame.Bomb != nil && frame.Bomb.SchemaID == "stratai.replay_objective@2" {
				return true
			}
		}
		for _, marker := range round.Events {
			if strings.HasPrefix(marker.Type, "bomb_") && (marker.ObjectiveSequence != 0 ||
				marker.PositionStatus != "" || len(marker.SourceEventIDs) != 0) {
				return true
			}
		}
	}
	return false
}

func assessCausalObjectiveReplay(replay *models.ReplayData, events []objective.Event, stats *objectiveQualityStats) {
	stats.replayProjectionAvailable = true
	stats.replayProjectionExpected = len(events)
	unmatched := make(map[string]objective.Event, len(events))
	for _, event := range events {
		unmatched[event.ID] = event
	}
	for _, round := range replay.Rounds {
		var previousSequence uint64
		previousTick := -1
		terminal := false
		for _, marker := range round.Events {
			if !strings.HasPrefix(marker.Type, "bomb_") {
				continue
			}
			stats.replayProjectionActual++
			event, found := unmatched[marker.ID]
			if !found {
				stats.addReplayProjectionMismatch("unexpected or repeated %s in round %d tick %d", marker.Type, round.Round, marker.Tick)
				continue
			}
			delete(unmatched, marker.ID)
			if terminal || previousTick > marker.Tick || previousSequence >= marker.ObjectiveSequence {
				stats.addReplayProjectionMismatch("invalid objective sequence for %s in round %d tick %d", marker.Type, round.Round, marker.Tick)
			}
			if field := causalObjectiveMarkerDifference(round.Round, marker, event); field != "" {
				stats.addReplayProjectionMismatch("incorrect %s for %s in round %d tick %d", field, marker.Type, round.Round, marker.Tick)
			}
			terminal = terminal || event.Type == objective.EventDefuse || event.Type == objective.EventExplode
			previousTick, previousSequence = marker.Tick, marker.ObjectiveSequence
		}
	}
	for _, event := range events {
		if _, missing := unmatched[event.ID]; missing {
			stats.addReplayProjectionMismatch("missing %s in round %d tick %d", event.Type, event.Round, event.Tick)
		}
	}
}

func causalObjectiveMarkerDifference(round int, marker models.ReplayEvent, event objective.Event) string {
	switch {
	case round != event.Round || marker.Tick != event.Tick || marker.Type != "bomb_"+string(event.Type):
		return "event identity"
	case len(marker.SourceEventIDs) != 1 || marker.SourceEventIDs[0] != event.ID || marker.Source != event.Source:
		return "event provenance"
	case marker.AvailabilityTick != event.Tick || marker.ObjectiveSequence != event.Sequence:
		return "availability or sequence"
	case marker.PlayerID != event.Actor.SteamID || marker.PlayerTeam != event.Actor.Side || marker.Site != event.Site:
		return "actor or site"
	case marker.ObjectivePhase != event.PhaseAfter || marker.ObjectiveState != event.StateAfter:
		return "state or phase"
	case marker.PositionStatus != objective.PositionUnavailable || marker.PositionSource != "actor_event_not_object_position" ||
		marker.X != 0 || marker.Y != 0 || marker.Z != 0:
		// Coordinates in the callback may describe the actor or a retained
		// observation. Current C4 geometry is exposed only by sampled frames.
		return "object position"
	}
	return ""
}
