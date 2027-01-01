"""Compare V1 and V2.4 on identical original and fresh validation studies only."""
import argparse
import json
from pathlib import Path
from archive_run import sha256
from nodules.core import evaluate_studies, group_boxes
from validation_error_analysis import THRESHOLDS, summarize, validation_rows


def validation_partitions(old, new):
    if set(old.values()) != {"train", "val", "test"} or set(new.values()) != {"train", "val", "test"}:
        raise ValueError("Expected complete patient-level splits")
    if any(new.get(p) != part for p, part in old.items() if part != "test"):
        raise ValueError("Original development membership changed")
    if any(p in new for p, part in old.items() if part == "test"):
        raise ValueError("Original independent test overlaps new split")
    original = {p for p, part in old.items() if part == "val"}
    fresh = {p for p, part in new.items() if part == "val" and p not in old}
    if not original or not fresh:
        raise ValueError("Both original and fresh validation cohorts are required")
    return {"original_validation": original, "fresh_validation": fresh, "combined_validation": original | fresh}


def report_studies(studies):
    return {"scans": len(studies), "reference_lesions": sum(len(refs) for _, refs in studies),
            "operating_points": evaluate_studies(studies, thresholds=THRESHOLDS),
            "size_strata": {str(t): summarize(studies, t)[0] for t in THRESHOLDS}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--old-split", default="experiments/cohorts/expanded_split.json")
    p.add_argument("--new-split", default="data/v24_cohort/split.json")
    p.add_argument("--manifest", default="data/v24_cohort/val.csv")
    p.add_argument("--v1-weights", default="runs/detect/runs/expanded_25d/weights/best.pt")
    p.add_argument("--v24-weights", default="runs/detect/runs/expanded_25d_v24/weights/best.pt")
    p.add_argument("--device", default="mps")
    p.add_argument("--output", required=True)
    a = p.parse_args()
    out = Path(a.output)
    if out.exists():
        p.error("Output exists; choose a new filename")
    old = json.loads(Path(a.old_split).read_text())
    new = json.loads(Path(a.new_split).read_text())
    partitions = validation_partitions(old, new)
    rows = validation_rows(a.manifest, a.new_split)
    weights = {"v1": Path(a.v1_weights), "v24": Path(a.v24_weights)}
    hashes = {name: sha256(path) for name,path in weights.items()}
    if hashes["v1"] == hashes["v24"]:
        raise ValueError("The two checkpoints are identical")
    expected = json.loads(Path("experiments/expansion-006-context/run/provenance.json").read_text())["local_checkpoint_hashes"]["best.pt"]["sha256"]
    if hashes["v1"] != expected:
        raise ValueError("V1 checkpoint does not match original archived fingerprint")
    from nodules.dicom_io import read_ct
    from nodules.lidc import read_annotations
    from nodules.detector import predict
    results = {name: {} for name in weights}
    for i, row in enumerate(rows, 1):
        print(f"Validation scan {i}/{len(rows)}: both models", flush=True)
        vol, spacing, z, uid = read_ct(row["dicom_dir"], row.get("series_uid") or None)
        refs = group_boxes(read_annotations(row["xml_path"], z, spacing, series_uid=uid), spacing, min_slices=1)
        for name,path in weights.items():
            preds = predict(vol, path, confidence=.05, device=a.device, input_mode="2.5d", imgsz=640)
            results[name][row["patient_id"]] = (group_boxes(preds, spacing), refs)
    report = {"partition": "validation only", "input_mode": "2.5d", "imgsz": 640, "inference_confidence_floor": .05, "match_tolerance_mm": 5, "checkpoint_sha256": hashes,
              "split_sha256": {"v1": sha256(Path(a.old_split)), "v24": sha256(Path(a.new_split))}, "models": {}}
    for name,studies in results.items():
        report["models"][name] = {part: report_studies([studies[p] for p in sorted(ids)]) for part,ids in partitions.items()}
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    for part in partitions:
        print("\n" + part)
        for name in weights:
            point = report["models"][name][part]["operating_points"][0]
            print(f"{name}: {point['tp']}/{point['tp']+point['fn']} matched, sensitivity {point['sensitivity']:.2%}, FP/scan {point['fp_per_scan']:.3f}")
    print(f"Aggregate report: {out}")


if __name__ == "__main__":
    main()
