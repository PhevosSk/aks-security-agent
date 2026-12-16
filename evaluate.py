"""Score report IDs against deterministic ground truth; not semantic verification."""
import argparse
import json
from pathlib import Path

def score(expected, predicted):
    if not isinstance(predicted,list) or any(not isinstance(x,str) for x in predicted):
        raise ValueError("finding_ids must be an array of strings")
    expected, actual = set(expected), set(predicted)
    tp, fp, fn = len(expected & actual), len(actual - expected), len(expected - actual)
    return {"true_positives":tp,"false_positives":fp,"false_negatives":fn,
            "precision":tp/(tp+fp) if tp+fp else float(not expected),
            "recall":tp/(tp+fn) if tp+fn else 1.0,
            "unsupported_ids": sorted(actual - expected),
            "missing_ids": sorted(expected - actual),
            "duplicate_ids":len(predicted)-len(actual)}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("evidence",type=Path)
    p.add_argument("report",type=Path)
    a = p.parse_args()
    evidence = json.loads(a.evidence.read_text())
    report = json.loads(a.report.read_text())
    result = score([x["id"] for x in evidence["findings"]],report["finding_ids"])
    print(json.dumps(result,indent=2))
    raise SystemExit(int(result["precision"] < .95 or result["recall"] < .95 or result["duplicate_ids"] > 0))
