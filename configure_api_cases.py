"""Approve selected original validation cases and create a private local API token."""
import argparse
import csv
import secrets
from pathlib import Path

from nodules.research_viewer import get_cases

ROOT = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case-index", type=int, nargs="+", default=[1],
                   help="Zero-based indices in the original validation manifest; approve only reviewed public CTs")
    a = p.parse_args()
    rows = get_cases(ROOT)
    if not 1 <= len(set(a.case_index)) == len(a.case_index) <= 3 or any(i < 0 or i >= len(rows) for i in a.case_index):
        p.error("Select one to three distinct valid indices")
    path = ROOT/"data/api_cases.csv"
    with path.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["patient_id", "series_uid", "dicom_dir", "xml_path"], extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows[i] for i in a.case_index)
    path.chmod(0o600)
    token = ROOT/"data/api_token.txt"
    if not token.exists():
        import os
        fd = os.open(token, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_urlsafe(32)+"\n")
    print("Approved research cases configured; token saved privately. No scan or token printed.")


if __name__ == "__main__":
    main()
