"""Audit downloaded CT geometry and XML alignment before freezing a research cohort."""
import argparse
import csv
from pathlib import Path
import xml.etree.ElementTree as ET
import pydicom
from nodules.dicom_io import read_ct
from nodules.lidc import read_annotations

FIELDS = ["patient_id","series_uid","dicom_files","slices","spacing_z_mm","spacing_y_mm","spacing_x_mm",
          "reader_sessions","nodule_marks","roi_count","roi_sop_z_mismatch",
          "consensus_slice_boxes","positive_slices","status","reason"]


def audit(row):
    result = dict.fromkeys(FIELDS, "")
    result.update(patient_id=row["patient_id"], series_uid=row["series_uid"])
    try:
        root = ET.parse(row["xml_path"]).getroot()
        for node in root.iter():
            node.tag = node.tag.split("}")[-1]
        sessions = root.findall(".//readingSession")
        rois = root.findall(".//roi")
        result.update(reader_sessions=len(sessions), nodule_marks=len(root.findall(".//unblindedReadNodule")),
                      roi_count=len(rois))
        instance_z = {}
        files = list(Path(row["dicom_dir"]).rglob("*.dcm"))
        result["dicom_files"] = len(files)
        for file in files:
            ds = pydicom.dcmread(file, stop_before_pixels=True,
                     specific_tags=["SeriesInstanceUID","SOPInstanceUID","ImagePositionPatient","Modality","ImageType","NumberOfFrames"])
            if str(ds.get("SeriesInstanceUID")) != row["series_uid"] or ds.get("Modality") != "CT":
                continue
            if "LOCALIZER" in [str(v).upper() for v in ds.get("ImageType",[])] or int(ds.get("NumberOfFrames",1)) != 1:
                continue
            sop = str(ds.SOPInstanceUID)
            if sop in instance_z:
                raise ValueError("Duplicate SOP instance")
            instance_z[sop] = float(ds.ImagePositionPatient[2])
        mismatch = sum(roi.findtext("imageSOP_UID") not in instance_z or
                       abs(instance_z[roi.findtext("imageSOP_UID")] - float(roi.findtext("imageZposition"))) > .1
                       for roi in rois)
        result["roi_sop_z_mismatch"] = mismatch
        volume, spacing, z, uid = read_ct(row["dicom_dir"], row["series_uid"])
        result.update(slices=len(volume), spacing_z_mm=spacing[0], spacing_y_mm=spacing[1], spacing_x_mm=spacing[2])
        boxes = read_annotations(row["xml_path"], z, spacing, series_uid=uid)
        result.update(consensus_slice_boxes=len(boxes), positive_slices=len({b.z for b in boxes}))
        _, h, w = volume.shape
        if mismatch:
            result.update(status="review", reason="ROI SOP or z-coordinate mismatch")
        elif len(sessions) < 2:
            result.update(status="review", reason="Fewer than two reading sessions")
        elif any(b.x1 < 0 or b.y1 < 0 or b.x2 > w or b.y2 > h for b in boxes):
            result.update(status="review", reason="Box outside native image bounds")
        elif not boxes and result["nodule_marks"]:
            result.update(status="review", reason="Reader marks present but no consensus boxes")
        elif not boxes:
            result.update(status="pass_reference_negative", reason="No nodule marks; operational reference negative only")
        else:
            result.update(status="pass", reason="")
    except (ValueError, KeyError, AttributeError, IndexError, TypeError, RuntimeError, NotImplementedError, OSError, ET.ParseError) as exc:
        # Do not emit local paths in a portable audit table.
        reason = str(exc)
        result.update(status="review", reason=type(exc).__name__ + ": " + (reason if "/" not in reason else "details omitted; inspect locally"))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest",required=True)
    parser.add_argument("--output",required=True)
    a=parser.parse_args()
    with open(a.manifest,newline="") as handle:
        rows=list(csv.DictReader(handle))
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("x",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=FIELDS);writer.writeheader()
        for row in rows:
            result=audit(row)
            writer.writerow(result);handle.flush()
            print(result["patient_id"], result["status"],result["slices"],result["consensus_slice_boxes"],result["reason"],flush=True)


if __name__=="__main__":
    main()
