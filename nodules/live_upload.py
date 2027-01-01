"""Local-only research CT ZIP ingestion and frozen candidate inference."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from io import BytesIO
import json
import shutil
import stat
import zipfile

from .core import group_boxes, evaluate_studies
from .dicom_io import read_ct
from .lidc import read_annotations
from final_holdout import verified_selection
from archive_run import sha256

MAX_ZIP = 200 * 1024**2
MAX_EXPANDED = 400 * 1024**2
MAX_MEMBERS = 800
MAX_SLICES = 700
MAX_XML = 10 * 1024**2


def extract_ct_zip(raw, directory):
    """Flatten archive members to numbered files, never trusting supplied paths."""
    if not raw or len(raw) > MAX_ZIP:
        raise ValueError("ZIP must be nonempty and at most 200 MiB")
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        members = [m for m in archive.infolist() if not m.is_dir()
                   and not m.filename.startswith("__MACOSX/")
                   and Path(m.filename).name != ".DS_Store"]
        if not members or len(members) > MAX_MEMBERS or sum(m.file_size for m in members) > MAX_EXPANDED:
            raise ValueError("Archive exceeds file-count or expanded-size limit")
        for i, m in enumerate(members):
            if stat.S_ISLNK(m.external_attr >> 16) or m.flag_bits & 1:
                raise ValueError("Symlinks and encrypted members are unsupported")
            if m.file_size > 8 * 1024**2:
                raise ValueError("Individual slice file exceeds 8 MiB limit")
            # No original filename, path, or metadata appears in the result.
            with archive.open(m) as source, (Path(directory)/f"slice_{i:04d}").open("xb") as target:
                shutil.copyfileobj(source, target, length=1024**2)


def guard_public_lidc_files(directory, forbidden):
    """Only known de-identified LIDC research series; reject archived test IDs."""
    import pydicom
    from pydicom.errors import InvalidDicomError
    ids = set()
    for path in Path(directory).iterdir():
        try:
            ds = pydicom.dcmread(path, stop_before_pixels=True)
        except InvalidDicomError:
            continue
        if ds.get("Modality") != "CT":
            continue
        pid = str(ds.get("PatientID", ""))
        if not pid.startswith("LIDC-IDRI-") or not pid[10:].isdigit():
            raise ValueError("Use verified public de-identified LIDC-IDRI DICOM studies only")
        if pid in forbidden:
            raise ValueError("The locked independent-test partition is not available for new experiments")
        ids.add(pid)
    if len(ids) != 1:
        raise ValueError("Upload exactly one LIDC-IDRI research study")


def verified_upload_model(root, model):
    root = Path(root)
    old_split = root/"experiments/cohorts/expanded_split.json"
    experiment = root/"experiments/v2-004-cohort-expansion"
    new_split = experiment/"cohort-split.json"
    selection_v24 = json.loads((experiment/"final-selection.json").read_text())
    test = json.loads((experiment/"independent-test.json").read_text())
    hashes = selection_v24["artifact_sha256"]
    if test["selection"] != selection_v24 or sha256(experiment/"final-selection.json") != test["selection_sha256"]:
        raise ValueError("Frozen selection fingerprint mismatch")
    for path, key in ((old_split,"old_split"),(new_split,"new_split"),(experiment/"validation.json","validation")):
        if sha256(path) != hashes[key]:
            raise ValueError("Frozen cohort or validation fingerprint mismatch")
    forbidden = {pid for path in (old_split,new_split) for pid,part in json.loads(path.read_text()).items() if part == "test"}
    if model == "v1":
        args = SimpleNamespace(selection=root/"experiments/final-selection.json", validation=root/"experiments/expansion-006-context/paired_validation_errors.json", split_file=old_split, run_root=root/"runs/detect/runs")
        selection, weights = verified_selection(args)
    elif model == "v24":
        selection = selection_v24
        weights = root/"runs/detect/runs/expanded_25d_v24/weights/best.pt"
        if selection["selected_model"] != "v24" or (selection["confidence_threshold"],selection["inference_confidence_floor"],selection["match_tolerance_mm"],selection["imgsz"],selection["input_mode"]) != (.10,.05,5.,640,"2.5d"):
            raise ValueError("Unexpected frozen configuration")
    else:
        raise ValueError("Unknown checkpoint")
    if sha256(weights) != hashes[model]:
        raise ValueError("Checkpoint fingerprint mismatch")
    return selection, weights, forbidden


def run_upload(root, raw_zip, xml_bytes=None, *, device="cpu", predictor=None, model="v24"):
    """Run the unchanged frozen detector; annotations, when supplied, are optional."""
    root = Path(root)
    selection, weights, forbidden = verified_upload_model(root, model)
    with TemporaryDirectory(prefix="nodule-research-") as temp:
        directory = Path(temp)
        extract_ct_zip(raw_zip, directory)
        guard_public_lidc_files(directory, forbidden)
        volume, spacing, positions, uid = read_ct(directory)
        if len(volume) > MAX_SLICES or volume.shape[1:] != (512, 512):
            raise ValueError("Use at most 700 standard 512×512 axial slices")
        refs = []
        if xml_bytes is not None:
            if not xml_bytes or len(xml_bytes) > MAX_XML:
                raise ValueError("Optional annotation XML must be at most 10 MiB")
            # Reject document type/entity declarations rather than accepting active XML.
            if b"<!doctype" in xml_bytes.lower() or b"<!entity" in xml_bytes.lower():
                raise ValueError("XML document type or entity declarations are unsupported")
            xml = directory/"reference.xml"
            xml.write_bytes(xml_bytes)
            refs = read_annotations(xml, positions, spacing, series_uid=uid)
        if predictor is None:
            from .detector import predict
            predictor = predict
        boxes = predictor(volume, weights, confidence=selection["inference_confidence_floor"],
                          device=device, input_mode=selection["input_mode"])
        findings = [f for f in group_boxes(boxes, spacing)
                    if f.confidence >= selection["confidence_threshold"]]
        metrics = None if xml_bytes is None else evaluate_studies(
            [(findings, group_boxes(refs, spacing, min_slices=1))],
            thresholds=(selection["confidence_threshold"],),
            tolerance_mm=selection["match_tolerance_mm"])[0]
        return {"volume": volume, "spacing": spacing, "findings": findings,
                "references": refs, "metrics": metrics, "selection": selection, "model": model}
