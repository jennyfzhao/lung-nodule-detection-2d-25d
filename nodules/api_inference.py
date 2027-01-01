"""Server-side allowlisted validation inference, never arbitrary uploads."""
import base64
import csv
import json
from io import BytesIO
from pathlib import Path

from .core import group_boxes, evaluate_studies
from .dicom_io import read_ct
from .lidc import read_annotations
from .live_upload import verified_upload_model, MAX_SLICES
from .research_viewer import draw_slice

MODELS = ("v1", "v24")


def load_cases(root):
    root = Path(root)
    old = json.loads((root/"experiments/cohorts/expanded_split.json").read_text())
    new = json.loads((root/"experiments/v2-004-cohort-expansion/cohort-split.json").read_text())
    with (root/"data/api_cases.csv").open() as f:
        rows = list(csv.DictReader(f))
    if not 1 <= len(rows) <= 3:
        raise ValueError("Approve one to three research cases")
    cases = {}
    for i, row in enumerate(rows, 1):
        pid = row["patient_id"]
        if old.get(pid) != "val" or new.get(pid) != "val":
            raise ValueError("Only original validation patients are permitted")
        if not row["series_uid"] or not pid.startswith("LIDC-IDRI-"):
            raise ValueError("Missing research series identity")
        if pid in {r["patient_id"] for r in cases.values()}:
            raise ValueError("Duplicate approved patient")
        cases[f"case-{i:02d}"] = row
    return cases


def run_case(root, row, model, device="cpu", predictor=None):
    selection, weights, forbidden = verified_upload_model(root, model)
    if row["patient_id"] in forbidden:
        raise ValueError("Locked test patient")
    # Verify selected series identity before decoding and never accept visitor paths.
    import pydicom
    from pydicom.errors import InvalidDicomError
    count = 0
    for path in Path(row["dicom_dir"]).rglob("*"):
        if not path.is_file():
            continue
        try:
            ds = pydicom.dcmread(path, stop_before_pixels=True)
        except (InvalidDicomError, OSError):
            continue
        if ds.get("Modality") == "CT" and str(ds.get("SeriesInstanceUID")) == row["series_uid"]:
            if str(ds.get("PatientID")) != row["patient_id"]:
                raise ValueError("Series identity mismatch")
            if (int(ds.Rows), int(ds.Columns)) != (512, 512):
                raise ValueError("Unsupported geometry")
            count += 1
    if not 2 <= count <= MAX_SLICES:
        raise ValueError("Unsupported slice count")
    volume, spacing, positions, uid = read_ct(row["dicom_dir"], row["series_uid"])
    if len(volume) > MAX_SLICES or volume.shape[1:] != (512, 512):
        raise ValueError("Unsupported geometry")
    refs = read_annotations(row["xml_path"], positions, spacing, series_uid=uid)
    if predictor is None:
        from .detector import predict
        predictor = predict
    boxes = predictor(volume, weights, confidence=selection["inference_confidence_floor"],
                      device=device, input_mode=selection["input_mode"], imgsz=640)
    threshold = selection["confidence_threshold"]
    findings = [f for f in group_boxes(boxes, spacing) if f.confidence >= threshold]
    metrics = evaluate_studies([(findings, group_boxes(refs, spacing, min_slices=1))],
                               thresholds=(threshold,), tolerance_mm=selection["match_tolerance_mm"])[0]
    # Limit exposed previews and avoid raw DICOM, identifiers, paths, or metadata.
    candidates = [{"candidate": i, "score": round(f.confidence, 4),
                   "approx_box_mm": round(f.diameter_mm, 2),
                   "first_slice": int(f.boxes[0].z), "last_slice": int(f.boxes[-1].z)}
                  for i, f in enumerate(findings[:100], 1)]
    slices = list(dict.fromkeys(int(max(f.boxes, key=lambda b: b.score).z) for f in findings[:5]))
    if not slices:
        slices = [len(volume)//2]
    previews = []
    for z in slices:
        out = BytesIO()
        draw_slice(volume, z, findings, refs, show_references=True).save(out, format="PNG")
        previews.append({"slice": z, "png_base64": base64.b64encode(out.getvalue()).decode("ascii")})
    return {"research_only": True, "model": model, "threshold": threshold,
            "slices": len(volume), "candidate_count": len(findings), "candidates": candidates,
            "metrics": metrics, "previews": previews}
