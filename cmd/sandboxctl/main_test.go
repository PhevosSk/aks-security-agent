package main

import (
	"bytes"
	"encoding/json"
	"io"
	"strings"
	"testing"
	"time"
)

var now = time.Date(2026, 12, 19, 12, 0, 0, 0, time.UTC)

func TestPlanBoundaries(t *testing.T) {
	manifest, err := plan("audit-001", 30*time.Minute, now)
	if err != nil {
		t.Fatal(err)
	}
	items := manifest["items"].([]object)
	if len(items) != 5 {
		t.Fatalf("expected five baseline objects, got %d", len(items))
	}
	m := items[0]["metadata"].(metadata)
	if m.Name != "agent-task-audit-001" || m.Labels["pod-security.kubernetes.io/enforce"] != "restricted" ||
		m.Annotations[expiryKey] != "2026-12-19T12:30:00Z" {
		t.Fatal(m)
	}
	if items[1]["kind"] != "ServiceAccount" || items[1]["automountServiceAccountToken"] != false {
		t.Fatal("agent token must not be mounted")
	}
	spec := items[2]["spec"].(object)
	if len(spec["podSelector"].(object)) != 0 || strings.Join(spec["policyTypes"].([]string), ",") != "Ingress,Egress" ||
		spec["ingress"] != nil || spec["egress"] != nil {
		t.Fatal("network policy must deny all ingress and egress")
	}
	for i, item := range items[1:] {
		if item["metadata"].(object)["namespace"] != m.Name {
			t.Fatalf("object %d has wrong namespace", i)
		}
		for _, denied := range []string{"RoleBinding", "ClusterRoleBinding", "Secret", "Pod", "Job"} {
			if item["kind"] == denied {
				t.Fatalf("unexpected object %s", denied)
			}
		}
	}
	quota := items[3]["spec"].(object)["hard"].(map[string]string)
	if quota["pods"] != "1" || quota["persistentvolumeclaims"] != "0" || quota["limits.memory"] != "1Gi" {
		t.Fatal("quota is not bounded")
	}
}

func TestRejectInvalidInputs(t *testing.T) {
	for _, id := range []string{"", "kube/system", "foo:bar", "UPPER", "-start", "end-", strings.Repeat("x", 53)} {
		if _, err := plan(id, time.Minute, now); err == nil {
			t.Errorf("accepted invalid task ID %q", id)
		}
	}
	for _, ttl := range []time.Duration{0, -time.Minute, time.Second, time.Hour+time.Second} {
		if _, err := plan("ok", ttl, now); err == nil {
			t.Errorf("accepted invalid TTL %v", ttl)
		}
	}
	for _, args := range [][]string{{"apply"}, {"delete"}, {"plan", "--task-id", "ok", "--apply"}, {"expired", "extra"}} {
		if err := run(args, strings.NewReader(""), io.Discard, now); err == nil {
			t.Errorf("accepted prohibited or invalid command %v", args)
		}
	}
}

func TestExpiryCandidates(t *testing.T) {
	ns := func(name, id, uid, managed, expires string) object {
		return object{"metadata": metadata{Name:name, UID:uid, Labels:map[string]string{managedLabel:managed, taskLabel:id}, Annotations:map[string]string{expiryKey:expires}}}
	}
	expired := "2026-12-19T12:00:00Z"
	future := "2026-12-19T12:00:01Z"
	input := object{"apiVersion":"v1", "kind":"NamespaceList", "items":[]object{
		ns("agent-task-z", "z", "uid-z", "true", expired),
		ns("agent-task-a", "a", "uid-a", "true", expired),
		ns("agent-task-future", "future", "uid-f", "true", future),
		ns("kube-system", "system", "uid-s", "true", expired),
		ns("agent-task-unmanaged", "unmanaged", "uid-u", "false", expired),
		ns("agent-task-bad", "bad", "uid-b", "true", "invalid"),
		ns("agent-task-missing", "missing", "", "true", expired),
	}}
	data, err := json.Marshal(input)
	if err != nil {
		t.Fatal(err)
	}
	got, err := candidates(bytes.NewReader(data), now)
	if err != nil {
		t.Fatal(err)
	}
	if len(got) != 2 || got[0].Namespace != "agent-task-a" || got[1].UID != "uid-z" {
		t.Fatalf("unexpected expired candidates: %+v", got)
	}
	for _, invalid := range []string{"{}", "{", `{"apiVersion":"v1","kind":"PodList","items":[]}`, strings.Repeat("x", (4<<20)+1)} {
		if _, err := candidates(strings.NewReader(invalid), now); err == nil {
			t.Error("accepted invalid inventory")
		}
	}
}

func TestCLIOutput(t *testing.T) {
	var out bytes.Buffer
	if err := run([]string{"plan", "--task-id", "task1"}, strings.NewReader(""), &out, now); err != nil {
		t.Fatal(err)
	}
	if !json.Valid(out.Bytes()) {
		t.Fatal("expected valid JSON")
	}
	out.Reset()
	if err := run([]string{"expired"}, strings.NewReader(`{"apiVersion":"v1","kind":"NamespaceList","items":[]}`), &out, now); err != nil {
		t.Fatal(err)
	}
	if strings.TrimSpace(out.String()) != "[]" {
		t.Fatal("expected empty array")
	}
}
