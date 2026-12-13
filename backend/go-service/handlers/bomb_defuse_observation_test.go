package handlers

import (
	"testing"

	"cs2-demo-service/pkg/objective"
	st "github.com/markus-wa/demoinfocs-golang/v5/pkg/demoinfocs/sendtables"
)

func defuseEntity(class string, index int, fields map[string]any) *motionTestEntity {
	base := ownershipEntity{index: index, serial: 1, sourceTestEntity: sourceTestEntity{values: fields}}
	return &motionTestEntity{attemptTestEntity: &attemptTestEntity{ownershipEntity: base}, class: class}
}

func TestDefuseAbortFromNativeFrame(t *testing.T) {
	tests := []string{"confirmed", "native_abort_already_delivered", "completed", "exploded", "not_ticking",
		"defused", "missing_bomb_flag", "unknown_pawn_flag", "flags_disagree", "no_active_witness", "time_gap",
		"stale_handle", "replaced_bomb", "replaced_pawn", "ambiguous_bomb"}
	for _, mode := range tests {
		t.Run(mode, func(t *testing.T) {
			tracker := objective.NewTracker()
			tracker.BeginRound(1, 1)
			tracker.Plant(objective.EventInput{Round: 1, Tick: 10, Site: "A"})
			first := objective.EventInput{Round: 1, Tick: 100, Site: "A", Actor: objective.Actor{SteamID: 11, Side: "CT"}}
			kit := false
			first.HasKit = &kit
			start := tracker.DefuseStart(first)
			pawn := defuseEntity("CCSPlayerPawn", 5, map[string]any{"m_bIsDefusing": true})
			bomb := defuseEntity("CPlantedC4", 9, map[string]any{
				"m_hBombDefuser": uint64(1<<14 | 5), "m_bBeingDefused": true,
				"m_bBombTicking": true, "m_bBombDefused": false,
			})
			entities := map[int]st.Entity{5: pawn, 9: bomb}
			observation := nativeDefuseObservation{pawn: pawn, attemptID: start.AttemptID, activeTick: -1}
			if mode == "ambiguous_bomb" {
				entities[10] = defuseEntity("CPlantedC4", 10, bomb.values)
			}
			if mode != "no_active_witness" {
				if observation.atFrameEnd(tracker, entities, 101).ID != "" {
					t.Fatal("aborted during active defuse")
				}
			}
			bomb.values["m_bBeingDefused"], pawn.values["m_bIsDefusing"] = false, false
			tick := 102
			switch mode {
			case "native_abort_already_delivered":
				tracker.DefuseAbort(objective.EventInput{Round: 1, Tick: tick, Actor: first.Actor})
			case "completed":
				tracker.Defuse(objective.EventInput{Round: 1, Tick: tick, Actor: first.Actor})
			case "exploded":
				tracker.Explode(objective.EventInput{Round: 1, Tick: tick})
			case "not_ticking":
				bomb.values["m_bBombTicking"] = false
			case "defused":
				bomb.values["m_bBombDefused"] = true
			case "missing_bomb_flag":
				delete(bomb.values, "m_bBeingDefused")
			case "unknown_pawn_flag":
				pawn.values["m_bIsDefusing"] = 0
			case "flags_disagree":
				pawn.values["m_bIsDefusing"] = true
			case "time_gap":
				tick++
			case "stale_handle":
				bomb.values["m_hBombDefuser"] = uint64(2<<14 | 5)
			case "replaced_bomb":
				entities[9] = defuseEntity("CPlantedC4", 9, bomb.values)
			case "replaced_pawn":
				entities[5] = defuseEntity("CCSPlayerPawn", 5, pawn.values)
			}
			count := len(tracker.Events())
			end := observation.atFrameEnd(tracker, entities, tick)
			if mode != "confirmed" {
				if end.ID != "" || len(tracker.Events()) != count {
					t.Fatal("unsupported or duplicate abort")
				}
				return
			}
			if end.Tick != tick || end.Type != objective.EventDefuseAbort || end.Actor != first.Actor ||
				end.AttemptID != start.AttemptID || end.DurationTicks == nil || *end.DurationTicks != tick-first.Tick ||
				end.HasKit == nil || *end.HasKit || end.Source != objective.SourceDemoinfocsNativeSnapshot ||
				end.Position.Available() || end.EntityID == nil || *end.EntityID != bomb.ID() {
				t.Fatalf("incorrect native abort: %+v", end)
			}
			if observation.atFrameEnd(tracker, entities, tick).ID != "" ||
				!matchesRecoveredAbort(end, tracker.Snapshot(), first.Actor.SteamID) ||
				!matchesRecoveredAbort(end, tracker.Snapshot(), 0) {
				t.Fatal("repeated observations or native callback would close the same attempt twice")
			}
			next := objective.EventInput{Round: 1, Tick: tick + 1, Site: "A", Actor: objective.Actor{SteamID: 22, Side: "CT"}}
			withKit := true
			next.HasKit = &withKit
			second := tracker.DefuseStart(next)
			if !matchesRecoveredAbort(end, tracker.Snapshot(), first.Actor.SteamID) ||
				matchesRecoveredAbort(end, tracker.Snapshot(), next.Actor.SteamID) || matchesRecoveredAbort(end, tracker.Snapshot(), 0) {
				t.Fatal("a delayed abort would be applied to the new attempt")
			}
			next.Tick += 320
			success := tracker.Defuse(next)
			if success.AttemptID != second.AttemptID || success.AttemptID == end.AttemptID ||
				success.DurationTicks == nil || *success.DurationTicks != 320 || success.HasKit == nil || !*success.HasKit {
				t.Fatalf("second player's successful defuse was altered: %+v", success)
			}
		})
	}
}
