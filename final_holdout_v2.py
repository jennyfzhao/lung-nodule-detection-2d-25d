"""Freeze V2.4 at 0.10 with V1 as a pre-specified paired research comparator."""
import argparse
import json
from pathlib import Path
from archive_run import sha256
from compare_v24 import validation_partitions
from final_holdout import exact_test_rows, write_new
from nodules.core import evaluate_studies, group_boxes
from validation_error_analysis import summarize

THRESHOLD = .10
FLOOR = .05
TOLERANCE = 5.
SIZE = 640
MODE = "2.5d"


def file_hashes(paths):
    return {key: sha256(Path(path)) for key, path in paths.items()}


def build_selection(a):
    paths = {"old_split": a.old_split, "new_split": a.new_split, "validation": a.validation,
             "test_manifest": a.manifest, "v1": a.v1_weights, "v24": a.v24_weights}
    hashes = file_hashes(paths)
    old = json.loads(Path(a.old_split).read_text())
    new = json.loads(Path(a.new_split).read_text())
    parts = validation_partitions(old, new)
    rows = exact_test_rows(a.manifest, a.new_split)
    if len(rows) != 25 or len(parts["original_validation"]) != 8 or len(parts["fresh_validation"]) != 15:
        raise ValueError("Unexpected frozen cohort counts")
    report = json.loads(Path(a.validation).read_text())
    if report["partition"] != "validation only" or report["input_mode"] != MODE or report["imgsz"] != SIZE or report["inference_confidence_floor"] != FLOOR or report["match_tolerance_mm"] != TOLERANCE:
        raise ValueError("Unexpected validation protocol")
    if report["checkpoint_sha256"] != {k: hashes[k] for k in ("v1", "v24")} or report["split_sha256"] != {"v1": hashes["old_split"], "v24": hashes["new_split"]}:
        raise ValueError("Validation report does not fingerprint current checkpoints and splits")
    points = {}
    for model in ("v1", "v24"):
        points[model] = {}
        for part, ids in parts.items():
            record = report["models"][model][part]
            if record["scans"] != len(ids):
                raise ValueError("Validation report cohort size mismatch")
            points[model][part] = next(r for r in record["operating_points"] if r["threshold"] == THRESHOLD)
    return {"research_only": True, "selected_model": "v24", "comparator": "v1", "confidence_threshold": THRESHOLD,
            "input_mode": MODE, "imgsz": SIZE, "inference_confidence_floor": FLOOR, "match_tolerance_mm": TOLERANCE,
            "test_scans": len(rows), "artifact_sha256": hashes, "validation_operating_points": points,
            "rationale": "At 0.10 V2.4 matched 33/48 versus V1 28/48 fresh validation references and 42/61 versus 38/61 combined references, with 1.174 combined unmatched predictions per scan. Prioritize sensitivity; retain V1 at its original threshold as a prespecified same-cohort comparator. No new test predictions used."}


def evaluate(a):
    if not a.confirm_locked_test:
        raise ValueError("Explicit --confirm-locked-test is required")
    if Path(a.output).exists():
        raise FileExistsError("Preserve the existing independent result; do not rerun for tuning")
    selection = json.loads(Path(a.selection).read_text())
    if selection != build_selection(a):
        raise ValueError("Frozen selection or artifact fingerprint changed")
    rows = exact_test_rows(a.manifest, a.new_split)
    from nodules.dicom_io import read_ct
    from nodules.lidc import read_annotations
    from nodules.detector import predict
    models = {"v1": a.v1_weights, "v24": a.v24_weights}
    studies = {key: [] for key in models}
    for i, row in enumerate(rows, 1):
        print(f"Independent test scan {i}/{len(rows)}: both frozen models", flush=True)
        vol, spacing, z, uid = read_ct(row["dicom_dir"], row.get("series_uid") or None)
        refs = group_boxes(read_annotations(row["xml_path"], z, spacing, series_uid=uid), spacing, min_slices=1)
        for name, weights in models.items():
            preds = predict(vol, weights, confidence=FLOOR, device=a.device, input_mode=MODE, imgsz=SIZE)
            studies[name].append((group_boxes(preds, spacing), refs))
    metrics = {name: {"metrics": evaluate_studies(st, thresholds=(THRESHOLD,), tolerance_mm=TOLERANCE)[0],
                      "size_strata": summarize(st, THRESHOLD)[0]} for name, st in studies.items()}
    a1, a2 = (metrics[k]["metrics"] for k in ("v1", "v24"))
    result = {"partition": "new independent test", "research_only": True, "scans": len(rows),
              "reference_lesions": sum(len(refs) for _, refs in studies["v1"]), "selection_sha256": sha256(Path(a.selection)),
              "selection": selection, "models": metrics, "v24_minus_v1": {"sensitivity": a2["sensitivity"]-a1["sensitivity"], "fp_per_scan": a2["fp_per_scan"]-a1["fp_per_scan"]}}
    write_new(a.output, result)
    print(json.dumps(result, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--old-split", default="experiments/cohorts/expanded_split.json")
    p.add_argument("--new-split", default="data/v24_cohort/split.json")
    p.add_argument("--manifest", default="data/v24_cohort/test.csv")
    p.add_argument("--validation", default="experiments/v2-004-cohort-expansion/validation.json")
    p.add_argument("--v1-weights", default="runs/detect/runs/expanded_25d/weights/best.pt")
    p.add_argument("--v24-weights", default="runs/detect/runs/expanded_25d_v24/weights/best.pt")
    p.add_argument("--selection", default="experiments/v2-004-cohort-expansion/final-selection.json")
    subs = p.add_subparsers(dest="command", required=True)
    subs.add_parser("freeze")
    e = subs.add_parser("evaluate")
    e.add_argument("--device", default="mps")
    e.add_argument("--confirm-locked-test", action="store_true")
    e.add_argument("--output", default="data/v24_independent_test.json")
    a = p.parse_args()
    if a.command == "freeze":
        write_new(a.selection, build_selection(a))
        print(f"Selection frozen: {a.selection}. No test images or inference accessed.")
    else:
        evaluate(a)


if __name__ == "__main__":
    main()
