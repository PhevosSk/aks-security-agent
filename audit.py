"""Deterministic, read-only configuration assessment. No model dependency."""
import argparse
import json
from pathlib import Path

RULES = (
    ("K01", "privileged", True, "high"),
    ("K02", "allowPrivilegeEscalation", True, "medium"),
    ("K03", "runAsNonRoot", False, "medium"),
    ("K04", "hostNetwork", True, "medium"),
    ("K05", "requests", False, "low"),
    ("K06", "limits", False, "low"),
)
AZURE_RULES = (
    ("A01", "privateCluster", False, "medium"),
    ("A02", "localAccountsDisabled", False, "medium"),
)

def findings(snapshot):
    result = []
    def add(rule, resource, field, observed, severity):
        result.append(dict(id=f"{rule}:{resource}", resource=resource,
                           field=field, observed=observed, severity=severity,
                           status="configuration-observed"))
    for w in snapshot.get("workloads", []):
        resource = f"{w['pod']}/{w['container']}"
        for rule, field, bad, severity in RULES:
            if w.get(field) is bad:
                add(rule, resource, field, bad, severity)
    for rule, field, bad, severity in AZURE_RULES:
        if snapshot.get("azure", {}).get(field) is bad:
            add(rule, "AKS", field, bad, severity)
    return sorted(result, key=lambda x: x["id"])

def assess(snapshot):
    """Emit only allowlisted fields; discard raw manifests and arbitrary annotations."""
    fields = {r[1] for r in RULES}
    workloads = []
    for w in snapshot.get("workloads", []):
        row = {k: w[k] for k in ("pod", "container")}
        for field in fields:
            value = w.get(field)
            row[field] = value if type(value) is bool else None
        workloads.append(row)
    azure = {}
    for field in ("privateCluster", "localAccountsDisabled", "oidcEnabled",
                  "workloadIdentityEnabled"):
        value = snapshot.get("azure", {}).get(field)
        azure[field] = value if type(value) is bool else None
    clean = {"scope": {"namespace": snapshot.get("scope", {}).get("namespace"),
                       "cluster": snapshot.get("scope", {}).get("cluster")},
             "workloads": workloads, "azure": azure}
    clean["findings"] = findings(clean)
    clean["coverage"] = {"unknown_workload_fields": sum(v is None for w in workloads
                       for k, v in w.items() if k in fields),
                         "unknown_azure_fields": sum(v is None for v in azure.values())}
    return clean

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("snapshot", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    with a.output.open("x") as f:
        json.dump(assess(json.loads(a.snapshot.read_text())), f, indent=2)
