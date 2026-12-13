package buildinfo

import (
	"os"
	"strings"
	"testing"
)

func TestDemoinfocsVersionMatchesServicePin(t *testing.T) {
	raw, err := os.ReadFile("../../go.mod")
	if err != nil {
		t.Fatal(err)
	}
	const module = "github.com/markus-wa/demoinfocs-golang/v5"
	for line := range strings.SplitSeq(string(raw), "\n") {
		fields := strings.Fields(strings.TrimPrefix(strings.TrimSpace(line), "require "))
		if len(fields) >= 2 && fields[0] == module {
			if fields[1] != DemoinfocsVersion {
				t.Fatalf("producer reports %s, go.mod requires %s", DemoinfocsVersion, fields[1])
			}
			return
		}
	}
	t.Fatal("demoinfocs module is missing from the service's go.mod")
}
