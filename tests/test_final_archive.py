"""Check published aggregate results without using scans or detector weights."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_final_archive_consistency():
    exp=ROOT/"experiments"
    selection=exp/"final-selection.json"
    r=json.loads((exp/"final-holdout/test_results.json").read_text())
    assert r["partition"]=="independent test" and r["research_only"]
    assert r["selection_sha256"]==digest(selection)
    assert r["selection"]==json.loads(selection.read_text())
    assert r["selection"]["split_sha256"]==digest(exp/"cohorts/expanded_split.json")
    assert r["selection"]["validation_sha256"]==digest(exp/"expansion-006-context/paired_validation_errors.json")
    m=r["metrics"]
    assert m["threshold"]==r["selection"]["confidence_threshold"]
    assert m["tp"]+m["fn"]==r["reference_lesions"]
    assert m["sensitivity"]==m["tp"]/r["reference_lesions"]
    assert m["precision"]==m["tp"]/(m["tp"]+m["fp"])
    assert m["fp_per_scan"]==m["fp"]/r["scans"]
