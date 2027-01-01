"""Freeze a V2 development cohort; keep the previous test excluded and reserve new patients."""
import argparse
import csv
import json
from pathlib import Path
import random
from freeze_expansion import PASS, read_csv, write_csv


def indexed(rows):
    by_id = {r["patient_id"]: r for r in rows}
    if len(by_id) != len(rows):
        raise ValueError("Duplicate patient IDs")
    return by_id


def freeze(old, old_split, new, qc, excluded, *, seed=43, test_count=25, val_count=15):
    old, new, qc = indexed(old), indexed(new), indexed(qc)
    if set(old) != set(old_split) or set(old_split.values()) != {"train", "val", "test"}:
        raise ValueError("Original manifest and split mismatch")
    if set(new) & (set(old) | set(excluded)):
        raise ValueError("New cohort overlaps previously selected patients")
    if set(new) != set(qc):
        raise ValueError("QC must cover every new patient")
    if len({r["series_uid"] for r in [*old.values(), *new.values()]}) != len(old)+len(new):
        raise ValueError("Repeated series UID")
    eligible = []
    for patient, row in new.items():
        if qc[patient]["series_uid"] != row["series_uid"]:
            raise ValueError("QC/manifest series identity mismatch")
        if qc[patient]["status"] in PASS:
            eligible.append(patient)
    if test_count < 1 or val_count < 1 or len(eligible) < test_count + val_count + 20:
        raise ValueError("Insufficient eligible patients for reserved validation/test and >=20 added training patients")
    eligible.sort()
    random.Random(seed).shuffle(eligible)
    split = {p: part for p, part in old_split.items() if part != "test"}
    for i, p in enumerate(eligible):
        split[p] = "test" if i < test_count else "val" if i < test_count+val_count else "train"
    all_rows = old | new
    return [all_rows[p] for p in sorted(split)], split


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--old-manifest", default="data/expanded_cohort/manifest.csv")
    p.add_argument("--old-split", default="experiments/cohorts/expanded_split.json")
    p.add_argument("--new-manifest", required=True)
    p.add_argument("--qc", required=True)
    p.add_argument("--prior-selection", nargs="+", required=True)
    p.add_argument("--output-dir", required=True)
    p.add_argument("--seed", type=int, default=43)
    p.add_argument("--test-count", type=int, default=25)
    p.add_argument("--val-count", type=int, default=15)
    a = p.parse_args()
    old_split = json.loads(Path(a.old_split).read_text())
    excluded = {r["PatientID"] for path in a.prior_selection for r in read_csv(path)}
    rows, split = freeze(read_csv(a.old_manifest), old_split, read_csv(a.new_manifest), read_csv(a.qc), excluded, seed=a.seed, test_count=a.test_count, val_count=a.val_count)
    out = Path(a.output_dir); out.mkdir(parents=True, exist_ok=False)
    write_csv(out/"manifest.csv", rows)
    (out/"split.json").write_text(json.dumps(split, indent=2)+"\n")
    for part in ("train", "val", "test"):
        write_csv(out/f"{part}.csv", [r for r in rows if split[r["patient_id"]] == part])
    write_csv(out/"fresh_val.csv", [r for r in rows if split[r["patient_id"]] == "val" and r["patient_id"] not in old_split])
    print({part: list(split.values()).count(part) for part in ("train", "val", "test")})
    print("Original test excluded; new test reserved. No predictions run.")


if __name__ == "__main__":
    main()
