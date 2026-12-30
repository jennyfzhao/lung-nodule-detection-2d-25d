"""Paired validation-only lesion-level error analysis with aggregate outputs.

Same core grouping/greedy center matching as evaluate.py. No clinical claims.
Optional private JSON provides coordinates for local manual anatomical review.
"""
import argparse
import csv
import json
import math
from pathlib import Path

from nodules.core import evaluate_studies, group_boxes

THRESHOLDS = (.1, .25, .5, .75)
MODELS = {"baseline": ("expanded_baseline", "2d"),
          "context": ("expanded_25d", "2.5d")}


def validation_rows(manifest, split_file):
    split = json.loads(Path(split_file).read_text())
    expected = {p for p, part in split.items() if part == "val"}
    with Path(manifest).open() as f:
        rows = list(csv.DictReader(f))
    ids = [r["patient_id"] for r in rows]
    if not expected or len(ids) != len(set(ids)) or set(ids) != expected:
        raise ValueError("Manifest must contain exactly the frozen validation patients, once each")
    return rows


def match(preds, refs, threshold, tolerance_mm=5.):
    unmatched = set(range(len(refs)))
    matched, false_pos = [], []
    for p in sorted(preds, key=lambda x: -x.confidence):
        if p.confidence < threshold:
            continue
        distances = [(math.dist(p.center_mm, refs[i].center_mm), i) for i in unmatched]
        if distances and min(distances)[0] <= tolerance_mm:
            i = min(distances)[1]
            unmatched.remove(i)
            matched.append((i, p))
        else:
            false_pos.append(p)
    return matched, false_pos, sorted(unmatched)


def size_bin(d):
    return "<6 mm" if d < 6 else "6–<10 mm" if d < 10 else ">=10 mm"


def summarize(studies, threshold):
    bins = {s: {"matched": 0, "missed": 0} for s in
            ("<6 mm", "6–<10 mm", ">=10 mm")}
    review = []
    for scan_i, (preds, refs) in enumerate(studies):
        matched, fp, missed = match(preds, refs, threshold)
        for i, p in matched:
            bins[size_bin(refs[i].diameter_mm)]["matched"] += 1
        for i in missed:
            bins[size_bin(refs[i].diameter_mm)]["missed"] += 1
            review.append({"scan_index": scan_i, "type": "missed_reference",
                           "center_mm": refs[i].center_mm,
                           "diameter_mm": refs[i].diameter_mm})
        for p in fp:
            review.append({"scan_index": scan_i, "type": "unmatched_prediction",
                           "center_mm": p.center_mm, "diameter_mm": p.diameter_mm,
                           "confidence": p.confidence})
    for row in bins.values():
        total = row["matched"] + row["missed"]
        row["sensitivity"] = row["matched"] / total if total else None
    return bins, review


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", default="data/expanded_cohort/val.csv")
    p.add_argument("--split-file", default="experiments/cohorts/expanded_split.json")
    p.add_argument("--run-root", default="runs/detect/runs")
    p.add_argument("--device", default="mps")
    p.add_argument("--output", default="data/paired_validation_errors.json")
    p.add_argument("--private-review", help="Optional local JSON, use only under ignored data/")
    args = p.parse_args()
    rows = validation_rows(args.manifest, args.split_file)
    from nodules.dicom_io import read_ct
    from nodules.lidc import read_annotations
    from nodules.detector import predict
    runs = {name: [] for name in MODELS}
    for i, row in enumerate(rows):
        print(f"Validation scan {i+1}/{len(rows)}", flush=True)
        vol, spacing, z, uid = read_ct(row["dicom_dir"], row.get("series_uid") or None)
        refs = group_boxes(read_annotations(row["xml_path"], z, spacing, series_uid=uid),
                           spacing, min_slices=1)
        for name, (run, mode) in MODELS.items():
            weights = Path(args.run_root) / run / "weights/best.pt"
            preds = predict(vol, weights, confidence=.05, device=args.device, input_mode=mode)
            runs[name].append((group_boxes(preds, spacing), refs))
    report = {"partition": "validation only", "scans": len(rows),
              "reference_lesions": sum(len(refs) for _, refs in runs["baseline"]),
              "matching": "greedy one-to-one center distance <=5 mm; grouped predictions",
              "size_definition": "largest in-plane reference box side, approximate",
              "models": {}}
    local = {}
    for name, studies in runs.items():
        points = evaluate_studies(studies, thresholds=THRESHOLDS)
        sizes = {}
        review = {}
        for t in THRESHOLDS:
            sizes[str(t)], review[str(t)] = summarize(studies, t)
            point = next(r for r in points if r["threshold"] == t)
            assert sum(v["matched"] for v in sizes[str(t)].values()) == point["tp"]
            assert sum(v["missed"] for v in sizes[str(t)].values()) == point["fn"]
        report["models"][name] = {"operating_points": points, "size_strata": sizes}
        local[name] = review
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n")
    if args.private_review:
        dest = Path(args.private_review)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps({"scan_index_order": [r["patient_id"] for r in rows],
                                    "errors": local}, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
