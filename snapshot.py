"""Validate and canonicalize an assessment snapshot at the collector/MCP boundary."""
import argparse
import hashlib
import json
from pathlib import Path
from audit import assess, RULES
from collector import name

MAX_BYTES = 512 * 1024
TOP = {"scope","workloads","azure","findings","coverage"}
FIELDS = {"pod","container"} | {r[1] for r in RULES}
AZURE = {"privateCluster","localAccountsDisabled","oidcEnabled","workloadIdentityEnabled"}

def unique_object(pairs):
    result = {}
    for k,v in pairs:
        if k in result:
            raise ValueError("duplicate JSON key")
        result[k] = v
    return result

def validate(data, namespace, cluster):
    if not isinstance(data,dict) or set(data) != TOP:
        raise ValueError("unexpected snapshot fields")
    if data["scope"] != {"namespace":name(namespace),"cluster":name(cluster)}:
        raise ValueError("scope mismatch")
    if not isinstance(data["workloads"],list):
        raise ValueError("invalid workloads")
    seen=set()
    for row in data["workloads"]:
        if not isinstance(row,dict) or set(row) != FIELDS:
            raise ValueError("unexpected workload fields")
        key=(name(row["pod"]),name(row["container"]))
        if key in seen:
            raise ValueError("duplicate workload identity")
        seen.add(key)
        for k in FIELDS-{"pod","container"}:
            if row[k] is not None and type(row[k]) is not bool:
                raise ValueError("invalid workload value")
    if not isinstance(data["azure"],dict) or set(data["azure"]) != AZURE:
        raise ValueError("unexpected Azure fields")
    if any(v is not None and type(v) is not bool for v in data["azure"].values()):
        raise ValueError("invalid Azure value")
    clean=assess(data)
    # Findings and coverage are derived, not trusted as assertions from the collector.
    if json.dumps(clean,sort_keys=True) != json.dumps(data,sort_keys=True):
        raise ValueError("snapshot does not match recomputed findings and coverage")
    return clean

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("destination",type=Path)
    p.add_argument("--namespace",required=True)
    p.add_argument("--cluster",required=True)
    a=p.parse_args()
    with a.source.open("rb") as f:
        raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise SystemExit("snapshot exceeds byte limit")
    data=validate(json.loads(raw,object_pairs_hook=unique_object),a.namespace,a.cluster)
    canonical=json.dumps(data,sort_keys=True,separators=(",",":")).encode()
    if len(canonical)>MAX_BYTES:
        raise SystemExit("canonical snapshot exceeds byte limit")
    with a.destination.open("xb") as f:
        f.write(canonical)
    print("Validated snapshot SHA256:",hashlib.sha256(canonical).hexdigest())
    print("Workloads:",len(data["workloads"]),"Findings:",len(data["findings"]))

if __name__=="__main__":
    main()
