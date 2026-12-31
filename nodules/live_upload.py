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


def run_upload(root, raw_zip, xml_bytes=None, *, device="cpu", predictor=None):
    """Run the unchanged frozen detector; annotations, when supplied, are optional."""
    root = Path(root)
    split_file = root/"experiments/cohorts/expanded_split.json"
    args = SimpleNamespace(selection=root/"experiments/final-selection.json",
        validation=root/"experiments/expansion-006-context/paired_validation_errors.json",
        split_file=split_file, run_root=root/"runs/detect/runs")
    selection, weights = verified_selection(args)
    split = json.loads(split_file.read_text())
    forbidden = {pid for pid, part in split.items() if part == "test"}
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
                "references": refs, "metrics": metrics, "selection": selection}
