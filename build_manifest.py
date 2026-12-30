"""Match downloaded DICOM series to frozen public study IDs and LIDC XML files."""
import argparse
import csv
from collections import defaultdict
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def xml_index(root):
    index = defaultdict(list)
    for path in sorted(Path(root).rglob("*.xml")):
        try:
            tree = ET.parse(path).getroot()
        except ET.ParseError:
            continue
        for node in tree.iter():
            node.tag = node.tag.split("}")[-1]
        uid = tree.findtext(".//SeriesInstanceUid")
        if uid:
            index[uid.strip()].append(path.resolve())
    return index


def dicom_index(root):
    import pydicom
    # The IDC download organizes one series per directory. Verify all headers
    # rather than inferring identity from a directory name.
    index = defaultdict(set)
    for path in sorted(Path(root).rglob("*.dcm")):
        ds = pydicom.dcmread(path, stop_before_pixels=True,
                             specific_tags=["PatientID", "SeriesInstanceUID", "Modality"])
        if ds.get("Modality") == "CT":
            index[(str(ds.PatientID), str(ds.SeriesInstanceUID))].add(path.parent.resolve())
    return index


def build_rows(selection, dicom, xml, splits=None, partitions=None):
    rows = []
    seen = set()
    for row in selection:
        patient, uid = row["PatientID"], row["SeriesInstanceUID"]
        if partitions and (splits or {}).get(patient) not in partitions:
            continue
        if (patient, uid) in seen:
            raise ValueError(f"Duplicate selection: {patient}, {uid}")
        seen.add((patient, uid))
        dirs, matches = dicom.get((patient, uid), set()), xml.get(uid, [])
        if len(dirs) != 1 or len(matches) != 1:
            raise ValueError(f"{patient}: {len(dirs)} CT directories, {len(matches)} XML matches")
        rows.append(dict(patient_id=patient, dicom_dir=str(next(iter(dirs))),
                         xml_path=str(matches[0]), series_uid=uid))
    if not rows:
        raise ValueError("No matching studies selected")
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dicom", required=True)
    p.add_argument("--annotations", required=True)
    p.add_argument("--selection", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--split-file")
    p.add_argument("--partition", nargs="+", choices=["train", "val", "test"])
    a = p.parse_args()
    if a.partition and not a.split_file:
        p.error("--partition requires --split-file")
    with open(a.selection, newline="") as f:
        selection = list(csv.DictReader(f))
    splits = json.loads(Path(a.split_file).read_text()) if a.split_file else None
    rows = build_rows(selection, dicom_index(a.dicom), xml_index(a.annotations),
                      splits, a.partition)
    output = Path(a.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Matched {len(rows)} CT series to unique XML files: {output}")


if __name__ == "__main__":
    main()
