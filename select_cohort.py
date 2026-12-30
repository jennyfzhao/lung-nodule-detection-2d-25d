"""Select reproducibly sampled IDC CT series with matching LIDC XML, or download a frozen selection."""
import argparse
import csv
from collections import Counter
from pathlib import Path
import random
import xml.etree.ElementTree as ET


def xml_series_counts(directory):
    counts = Counter()
    for path in Path(directory).rglob("*.xml"):
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError:
            continue
        for node in root.iter():
            node.tag = node.tag.split("}")[-1]
        uid = root.findtext(".//SeriesInstanceUid")
        if uid:
            counts[uid.strip()] += 1
    return counts


def sample_records(records, annotation_counts, existing_patients, count, seed):
    by_patient = {}
    for row in records:
        uid = row["SeriesInstanceUID"]
        patient = row["PatientID"]
        if annotation_counts[uid] != 1 or patient in existing_patients:
            continue
        by_patient.setdefault(patient, {})[uid] = row
    # Do not arbitrarily pick among multiple matching CT series.
    eligible = [next(iter(by_patient[p].values())) for p in sorted(by_patient)
                if len(by_patient[p]) == 1]
    if len(eligible) < count:
        raise ValueError(f"Only {len(eligible)} uniquely matched eligible patients")
    chosen = random.Random(seed).sample(eligible, count)
    return sorted(chosen, key=lambda r: r["PatientID"]), len(eligible)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    select = sub.add_parser("select")
    select.add_argument("--annotations", required=True)
    select.add_argument("--existing-manifest", required=True)
    select.add_argument("--count", type=int, default=50)
    select.add_argument("--seed", type=int, default=42)
    select.add_argument("--output", required=True)
    download = sub.add_parser("download")
    download.add_argument("--selection", required=True)
    download.add_argument("--destination", required=True)
    args = parser.parse_args()
    from idc_index import IDCClient
    client = IDCClient.client()
    if args.action == "select":
        if args.count < 1:
            parser.error("--count must be positive")
        with open(args.existing_manifest, newline="") as handle:
            existing = {r["patient_id"] for r in csv.DictReader(handle)}
        records = client.sql_query("""
            SELECT PatientID, SeriesInstanceUID, series_size_MB
            FROM index
            WHERE collection_id = 'lidc_idri' AND Modality = 'CT'
        """).to_dict("records")
        rows, eligible = sample_records(records, xml_series_counts(args.annotations), existing, args.count, args.seed)
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("x", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["PatientID", "SeriesInstanceUID", "series_size_MB"])
            writer.writeheader()
            writer.writerows(rows)
        total = sum(float(r["series_size_MB"]) for r in rows)
        print(f"Selected {len(rows)} of {eligible} eligible patients. Approximate data size: {total/1000:.2f} GB")
        print(f"Frozen selection written to {out}; no imaging files downloaded.")
    else:
        with open(args.selection, newline="") as handle:
            rows = list(csv.DictReader(handle))
        if not rows or len({r["PatientID"] for r in rows}) != len(rows):
            parser.error("Selection must contain one unique series per patient")
        destination = Path(args.destination).expanduser().resolve()
        destination.mkdir(parents=True, exist_ok=True)
        client.download_dicom_series(
            seriesInstanceUID=[r["SeriesInstanceUID"] for r in rows],
            downloadDir=str(destination))
        print(f"Download requested for {len(rows)} series at {destination}")


if __name__ == "__main__":
    main()
