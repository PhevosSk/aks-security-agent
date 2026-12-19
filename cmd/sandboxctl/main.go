// sandboxctl is an offline planner. It deliberately has no Kubernetes client,
// subprocess execution, network access, or credential handling.
package main

import (
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"regexp"
	"sort"
	"time"
)

const (
	prefix       = "agent-task-"
	managedLabel = "agent-platform.io/managed"
	taskLabel    = "agent-platform.io/task-id"
	expiryKey    = "agent-platform.io/expires-at"
)

var taskIDPattern = regexp.MustCompile(`^[a-z0-9]([a-z0-9-]{0,50}[a-z0-9])?$`)

type object = map[string]any

type metadata struct {
	Name        string            `json:"name"`
	UID         string            `json:"uid,omitempty"`
	Labels      map[string]string `json:"labels"`
	Annotations map[string]string `json:"annotations"`
}

type namespaceList struct {
	APIVersion string `json:"apiVersion"`
	Kind       string `json:"kind"`
	Items      []struct {
		Kind string `json:"kind"`
		Metadata metadata `json:"metadata"`
	} `json:"items"`
}

type expiryCandidate struct {
	Namespace string `json:"namespace"`
	UID       string `json:"uid"`
	ExpiresAt string `json:"expiresAt"`
}

func plan(id string, ttl time.Duration, now time.Time) (object, error) {
	if !taskIDPattern.MatchString(id) {
		return nil, errors.New("task ID must be 1-52 lowercase alphanumeric/hyphen characters, with alphanumeric ends")
	}
	if ttl < time.Minute || ttl > time.Hour {
		return nil, errors.New("TTL must be between 1m and 1h")
	}
	ns := prefix + id
	labels := map[string]string{
		managedLabel: "true",
		taskLabel: id,
		"pod-security.kubernetes.io/enforce": "restricted",
		"pod-security.kubernetes.io/audit": "restricted",
		"pod-security.kubernetes.io/warn": "restricted",
	}
	namespaced := func(api, kind, name string) object {
		return object{"apiVersion": api, "kind": kind, "metadata": object{"name": name, "namespace": ns}}
	}
	account := namespaced("v1", "ServiceAccount", "agent")
	account["automountServiceAccountToken"] = false
	network := namespaced("networking.k8s.io/v1", "NetworkPolicy", "default-deny")
	network["spec"] = object{"podSelector": object{}, "policyTypes": []string{"Ingress", "Egress"}}
	quota := namespaced("v1", "ResourceQuota", "task-budget")
	quota["spec"] = object{"hard": map[string]string{
		"pods": "1", "requests.cpu": "500m", "limits.cpu": "1",
		"requests.memory": "512Mi", "limits.memory": "1Gi",
		"requests.ephemeral-storage": "512Mi", "limits.ephemeral-storage": "1Gi",
		"persistentvolumeclaims": "0", "services.loadbalancers": "0", "services.nodeports": "0",
	}}
	limits := namespaced("v1", "LimitRange", "task-defaults")
	limits["spec"] = object{"limits": []object{{
		"type": "Container",
		"defaultRequest": map[string]string{"cpu":"100m", "memory":"128Mi", "ephemeral-storage":"128Mi"},
		"default": map[string]string{"cpu":"500m", "memory":"256Mi", "ephemeral-storage":"256Mi"},
	}}}
	namespace := object{"apiVersion":"v1", "kind":"Namespace", "metadata": metadata{
		Name: ns, Labels: labels, Annotations: map[string]string{expiryKey: now.UTC().Add(ttl).Format(time.RFC3339Nano)},
	}}
	return object{"apiVersion":"v1", "kind":"List", "items":[]object{namespace, account, network, quota, limits}}, nil
}

// candidates reports only observed, managed, expired namespace identities.
// The caller must provide an inventory from a trusted source. No deletion occurs,
// and a future executor must revalidate ownership and use UID preconditions.
func candidates(r io.Reader, now time.Time) ([]expiryCandidate, error) {
	const maxInput = 4 << 20
	data, err := io.ReadAll(io.LimitReader(r, maxInput+1))
	if err != nil {
		return nil, err
	}
	if len(data) > maxInput {
		return nil, errors.New("inventory exceeds 4 MiB")
	}
	var inventory namespaceList
	if err := json.Unmarshal(data, &inventory); err != nil {
		return nil, fmt.Errorf("decode namespace inventory: %w", err)
	}
	if inventory.APIVersion != "v1" || (inventory.Kind != "NamespaceList" && inventory.Kind != "List") || inventory.Items == nil {
		return nil, errors.New("expected a v1 NamespaceList or List with items")
	}
	result := []expiryCandidate{}
	seen := map[string]bool{}
	for _, entry := range inventory.Items {
		if (inventory.Kind == "List" || entry.Kind != "") && entry.Kind != "Namespace" {
			continue
		}
		m := entry.Metadata
		id := m.Labels[taskLabel]
		if m.Labels[managedLabel] != "true" || !taskIDPattern.MatchString(id) || m.Name != prefix+id || m.UID == "" {
			continue
		}
		end, err := time.Parse(time.RFC3339Nano, m.Annotations[expiryKey])
		if err != nil || end.After(now) {
			continue
		}
		if seen[m.Name] {
			return nil, errors.New("duplicate expired namespace in inventory")
		}
		seen[m.Name] = true
		result = append(result, expiryCandidate{Namespace:m.Name, UID:m.UID, ExpiresAt:end.UTC().Format(time.RFC3339Nano)})
	}
	sort.Slice(result, func(i, j int) bool { return result[i].Namespace < result[j].Namespace })
	return result, nil
}

func run(args []string, input io.Reader, out io.Writer, now time.Time) error {
	if len(args) == 0 {
		return errors.New("usage: sandboxctl plan --task-id ID [--ttl 30m] | sandboxctl expired < namespace-list.json")
	}
	encoder := json.NewEncoder(out)
	encoder.SetIndent("", "  ")
	switch args[0] {
	case "plan":
		flags := flag.NewFlagSet("plan", flag.ContinueOnError)
		flags.SetOutput(io.Discard)
		id := flags.String("task-id", "", "unique task identifier")
		ttl := flags.Duration("ttl", 30*time.Minute, "task lifetime")
		if err := flags.Parse(args[1:]); err != nil {
			return err
		}
		if flags.NArg() != 0 {
			return errors.New("unexpected positional argument")
		}
		value, err := plan(*id, *ttl, now)
		if err != nil {
			return err
		}
		return encoder.Encode(value)
	case "expired":
		if len(args) != 1 {
			return errors.New("expired accepts namespace inventory on stdin only")
		}
		value, err := candidates(input, now)
		if err != nil {
			return err
		}
		return encoder.Encode(value)
	default:
		return errors.New("unknown command: only plan and expired are available")
	}
}

func main() {
	if err := run(os.Args[1:], os.Stdin, os.Stdout, time.Now()); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
