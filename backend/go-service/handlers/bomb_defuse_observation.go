package handlers

import (
	"cs2-demo-service/pkg/objective"

	st "github.com/markus-wa/demoinfocs-golang/v5/pkg/demoinfocs/sendtables"
)

// Source 2 can keep the old defuser handle after the player releases use.
// In that case demoinfocs has no handle update from which to emit an abort.
type nativeDefuseObservation struct {
	bomb, pawn st.Entity
	attemptID  string
	activeTick int
}

func matchesRecoveredAbort(event objective.Event, snapshot objective.Snapshot, actor uint64) bool {
	return event.ID != "" && event.Round == snapshot.Round &&
		(actor == event.Actor.SteamID || actor == 0 && snapshot.ActiveDefuseAttemptID == "")
}

func currentDefuserBomb(entities map[int]st.Entity, pawn st.Entity) st.Entity {
	var bomb st.Entity
	for _, entity := range entities {
		if entity.ServerClass().Name() != "CPlantedC4" {
			continue
		}
		_, target := c4Reference(supportProperty(entity, "m_hBombDefuser"), entities)
		if target == pawn {
			if bomb != nil {
				return nil
			}
			bomb = entity
		}
	}
	return bomb
}

// At FrameDone the usual abort, successful defuse and explosion callbacks for
// the frame have already run. Both flags must fall for this same live C4/pawn.
func (o *nativeDefuseObservation) atFrameEnd(tracker *objective.Tracker, entities map[int]st.Entity, tick int) objective.Event {
	snapshot := tracker.Snapshot()
	if snapshot.ActiveDefuseAttemptID != o.attemptID || snapshot.Phase != objective.PhaseDefusing || entities[o.pawn.ID()] != o.pawn {
		o.activeTick = -1
		return objective.Event{}
	}
	if o.bomb == nil {
		o.bomb = currentDefuserBomb(entities, o.pawn)
	}
	if o.bomb == nil || entities[o.bomb.ID()] != o.bomb {
		o.activeTick = -1
		return objective.Event{}
	}
	_, pawn := c4Reference(supportProperty(o.bomb, "m_hBombDefuser"), entities)
	bombFlag, bombKnown := supportProperty(o.bomb, "m_bBeingDefused").(bool)
	pawnFlag, pawnKnown := supportProperty(o.pawn, "m_bIsDefusing").(bool)
	previousTick := o.activeTick
	o.activeTick = -1
	if pawn != o.pawn || !bombKnown || !pawnKnown || bombFlag != pawnFlag ||
		supportProperty(o.bomb, "m_bBombTicking") != true || supportProperty(o.bomb, "m_bBombDefused") != false {
		return objective.Event{}
	}
	if bombFlag {
		o.activeTick = tick
		return objective.Event{}
	}
	if previousTick < 0 || tick < previousTick || tick-previousTick > 1 {
		return objective.Event{}
	}
	entityID := o.bomb.ID()
	return tracker.DefuseAbort(objective.EventInput{
		Round: snapshot.Round, Tick: tick, Actor: snapshot.Defuser, Site: snapshot.Site, EntityID: &entityID,
		Source: objective.SourceDemoinfocsNativeSnapshot, Position: objective.UnavailablePosition(objective.SourceDemoinfocsNativeSnapshot),
	})
}
