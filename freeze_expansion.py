"""Create a new split from audited studies, reserving fresh patients for validation and test."""
import argparse
import csv
import json
from pathlib import Path
import random

PASS = {"pass", "pass_reference_negative"}


def freeze(pilot, expanded, qc, *, seed=42):
    old_ids = {r["patient_id"] for r in pilot}
    new_ids = {r["patient_id"] for r in expanded}
    if len(old_ids) != len(pilot) or len(new_ids) != len(expanded) or old_ids & new_ids:
        raise ValueError("Expected exactly one series per unique patient; pilot and expansion must be disjoint")
    if set(qc) != new_ids:
        raise ValueError("QC must describe every expansion patient")
    eligible = []
    for row in expanded:
        audit = qc[row["patient_id"]]
        if audit["series_uid"] != row["series_uid"]:
            raise ValueError("QC/manifest series identity mismatch")
        if audit["status"] in PASS:
            eligible.append(row)
    ids = sorted(r["patient_id"] for r in eligible)
    if len(ids) < 5:
        raise ValueError("At least five newly eligible patients required")
    random.Random(seed).shuffle(ids)
    holdout = max(1, round(.2 * len(ids)))
    split = {r["patient_id"]: "train" for r in pilot}
    split.update({p: "test" if i < holdout else "val" if i < 2 * holdout else "train"
                  for i,p in enumerate(ids)})
    rows = sorted([*pilot, *eligible], key=lambda r:r["patient_id"])
    return rows, split


def read_csv(path):
    with open(path,newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with Path(path).open("x",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader();writer.writerows(rows)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pilot-manifest",required=True)
    p.add_argument("--expanded-manifest",required=True)
    p.add_argument("--qc",required=True)
    p.add_argument("--output-dir",required=True)
    p.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    pilot=read_csv(a.pilot_manifest);expanded=read_csv(a.expanded_manifest)
    qc_rows=read_csv(a.qc)
    qc={r["patient_id"]:r for r in qc_rows}
    if len(qc)!=len(qc_rows):
        p.error("Duplicate QC rows")
    rows,split=freeze(pilot,expanded,qc,seed=a.seed)
    out=Path(a.output_dir);out.mkdir(parents=True,exist_ok=False)
    write_csv(out/"manifest.csv",rows)
    (out/"split.json").write_text(json.dumps(split,indent=2)+"\n")
    for part in ("val","test"):
        write_csv(out/f"{part}.csv",[r for r in rows if split[r["patient_id"]]==part])
    print({p:sum(v==p for v in split.values()) for p in ("train","val","test")})


if __name__=="__main__":
    main()
