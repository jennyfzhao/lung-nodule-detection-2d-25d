"""Local, validation-only detector demo helpers. No patient upload or diagnosis."""
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageDraw

from final_holdout import verified_selection
from validation_error_analysis import validation_rows
from .core import group_boxes, window_hu
from .dicom_io import read_ct
from .lidc import read_annotations


def get_cases(root):
    root=Path(root)
    return validation_rows(root/"data/expanded_cohort/val.csv",
                           root/"experiments/cohorts/expanded_split.json")


def run_validation_case(root, case_index, device="mps", predictor=None):
    """Load one known validation series, verify frozen artifacts, run local inference."""
    root=Path(root)
    rows=get_cases(root)
    if not 0<=case_index<len(rows):
        raise ValueError("Unknown validation case")
    args=SimpleNamespace(selection=root/"experiments/final-selection.json",
                         validation=root/"experiments/expansion-006-context/paired_validation_errors.json",
                         split_file=root/"experiments/cohorts/expanded_split.json",
                         run_root=root/"runs/detect/runs")
    selection,weights=verified_selection(args)
    row=rows[case_index]
    volume,spacing,z,uid=read_ct(row["dicom_dir"],row.get("series_uid") or None)
    references=read_annotations(row["xml_path"],z,spacing,series_uid=uid)
    if predictor is None:
        from .detector import predict
        predictor=predict
    boxes=predictor(volume,weights,confidence=selection["inference_confidence_floor"],
                    device=device,input_mode=selection["input_mode"])
    findings=[f for f in group_boxes(boxes,spacing)
              if f.confidence>=selection["confidence_threshold"]]
    return {"volume":volume,"spacing":spacing,"references":references,
            "findings":findings,"selection":selection}


def draw_slice(volume,z,findings,references=(),show_predictions=True,show_references=False):
    """Render central axial image with separate reference/prediction rectangles."""
    img=Image.fromarray(window_hu(volume[z])).convert("RGB")
    draw=ImageDraw.Draw(img)
    if show_references:
        for b in references:
            if b.z==z:
                draw.rectangle((b.x1,b.y1,b.x2,b.y2),outline="#52e3b0",width=2)
    if show_predictions:
        for i,f in enumerate(findings,1):
            for b in f.boxes:
                if b.z==z:
                    draw.rectangle((b.x1,b.y1,b.x2,b.y2),outline="#ffb347",width=2)
                    draw.text((b.x1,max(0,b.y1-14)),f"#{i}",fill="#ffb347")
    return img
