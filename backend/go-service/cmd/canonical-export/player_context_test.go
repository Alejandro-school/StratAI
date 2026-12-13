package main

import (
	"bytes"
	"io"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"cs2-demo-service/models"
	parserpkg "cs2-demo-service/parser"
)

func TestPlayerContextIsAStandaloneExportMode(t *testing.T) {
	args := []string{"--demo", "input.dem", "--output", "temp", "--alias", "demo-fixture", "--checksum", "fixture", "--player-context"}
	if _, err := parseOptions(args, io.Discard); err != nil {
		t.Fatal(err)
	}
	for _, mode := range []string{"--navigation-smoke", "--ai-coach-smoke", "--ai-coach-economy-candidate", "--ai-coach-support-visual-contact-candidate", "--ai-coach-spatial-candidate"} {
		if _, err := parseOptions(append(args, mode), io.Discard); err == nil {
			t.Errorf("player context unexpectedly accepts %s", mode)
		}
	}
}

func TestPlayerContextRejectsUnsafeDestinationBeforeParsing(t *testing.T) {
	demo, checksum := writeDemoFixture(t)
	alias := "demo-" + checksum[:20]
	nonempty := emptySmokeOutputRoot(t)
	if err := os.WriteFile(filepath.Join(nonempty, "original"), []byte("retained"), 0o600); err != nil {
		t.Fatal(err)
	}
	for _, root := range []string{nonempty, ".", filepath.Join(t.TempDir(), "missing")} {
		var stdout bytes.Buffer
		code := run([]string{"--player-context", "--demo", demo, "--checksum", checksum, "--alias", alias, "--output", root},
			&stdout, io.Discard, dependencies{parsePlayerContext: func(string) (*parserpkg.ParseDemoResult, error) {
				t.Fatal("parser called before checking the destination")
				return nil, nil
			}})
		if code != 6 || !strings.Contains(stdout.String(), "smoke_output_rejected") {
			t.Errorf("unsafe destination accepted or wrong failure: code %d, %s", code, &stdout)
		}
	}
}

func TestPlayerContextSelectsEnrichedParserAndTemporaryBundle(t *testing.T) {
	demo, checksum := writeDemoFixture(t)
	alias := "demo-" + checksum[:20]
	root := emptySmokeOutputRoot(t)
	ctx := &models.DemoContext{ReplayData: &models.ReplayData{}}
	calls := 0
	deps := dependencies{
		parsePlayerContext: func(path string) (*parserpkg.ParseDemoResult, error) {
			calls++
			if path != demo {
				t.Fatalf("unexpected demo passed to enriched parser")
			}
			return &parserpkg.ParseDemoResult{Context: ctx}, nil
		},
		export: func(parsed *models.DemoContext, sourceAlias, output, _ string, provenance models.CanonicalExportProvenance) error {
			if parsed != ctx || sourceAlias != alias || provenance.DemoChecksum != checksum {
				t.Fatal("unexpected context, alias or checksum in the temporary export")
			}
			return os.Mkdir(filepath.Join(output, "match_"+alias), 0o700)
		},
	}
	var stdout, stderr bytes.Buffer
	code := run([]string{"--player-context", "--demo", demo, "--checksum", checksum, "--alias", alias, "--output", root}, &stdout, &stderr, deps)
	if code != 0 || calls != 1 {
		t.Fatalf("exit %d, enriched parser calls %d, stdout=%s stderr=%s", code, calls, &stdout, &stderr)
	}
	if _, err := os.Stat(filepath.Join(root, "smoke_run_"+alias, "match_"+alias)); err != nil {
		t.Fatal(err)
	}
	if _, err := os.Stat(filepath.Join(root, "match_"+alias)); !os.IsNotExist(err) {
		t.Fatalf("unexpected normal publication: %v", err)
	}
}

func TestPlayerContextRejectsMissingReplayBeforeExporting(t *testing.T) {
	demo, checksum := writeDemoFixture(t)
	var stdout bytes.Buffer
	code := run([]string{"--player-context", "--demo", demo, "--checksum", checksum, "--alias", "demo-" + checksum[:20], "--output", emptySmokeOutputRoot(t)},
		&stdout, io.Discard, dependencies{parsePlayerContext: func(string) (*parserpkg.ParseDemoResult, error) {
			return &parserpkg.ParseDemoResult{Context: &models.DemoContext{}}, nil
		}})
	if code != 4 || !strings.Contains(stdout.String(), "player_context_replay_unavailable") {
		t.Fatalf("exit %d, stdout=%s", code, &stdout)
	}
}
