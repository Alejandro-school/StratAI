package api

import (
	"context"
	"errors"
	"reflect"
	"testing"
	"time"
)

func TestWaitForAnalysisLock(t *testing.T) {
	unavailable := errors.New("test store unavailable")
	for _, tc := range []struct {
		name                                  string
		unlockAt, publishAt, failAt, cancelAt int
		owned                                 bool
		wantErr                               error
		timeline                              []string
	}{
		{"previous owner releases", 1, 0, 0, 0, true, nil, []string{"manifest", "manifest", "claim"}},
		{"lease expires after contention", 2, 0, 0, 0, true, nil, []string{"manifest", "manifest", "claim", "manifest", "claim"}},
		{"publication wins over expired lease", 2, 3, 0, 0, false, nil, []string{"manifest", "manifest", "claim", "manifest"}},
		{"already published", 1, 1, 0, 0, false, nil, []string{"manifest"}},
		{"active owner until cancellation", 0, 0, 0, 2, false, context.Canceled, []string{"manifest", "manifest", "claim", "manifest", "claim"}},
		{"store error during claim", 0, 0, 1, 0, false, unavailable, []string{"manifest", "manifest", "claim"}},
	} {
		t.Run(tc.name, func(t *testing.T) {
			ctx, cancel := context.WithTimeout(t.Context(), 200*time.Millisecond)
			defer cancel()
			ticks := make(chan time.Time, 2)
			ticks <- time.Unix(2, 0)
			ticks <- time.Unix(4, 0)
			var calls []string
			reads, claims := 0, 0
			owned, err := waitForAnalysisLock(ctx, ticks, func() bool {
				calls = append(calls, "manifest")
				reads++
				return reads == tc.publishAt
			}, func() (bool, error) {
				calls = append(calls, "claim")
				claims++
				if claims == tc.cancelAt {
					cancel()
				}
				if claims == tc.failAt {
					return false, unavailable
				}
				return claims == tc.unlockAt, nil
			})
			if owned != tc.owned || !errors.Is(err, tc.wantErr) || !reflect.DeepEqual(calls, tc.timeline) {
				t.Fatalf("owned=%v err=%v checks=%v, expected %v %v %v", owned, err, calls, tc.owned, tc.wantErr, tc.timeline)
			}
		})
	}
}
