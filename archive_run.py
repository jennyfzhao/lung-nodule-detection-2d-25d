"""Archive aggregate YOLO experiment artifacts only; exclude scans, overlays, weights and local paths."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import shutil

PLOTS = ("results.svg", "results.png", "BoxPR_curve.svg", "BoxPR_curve.png",
         "BoxF1_curve.svg", "BoxF1_curve.png", "BoxP_curve.svg", "BoxP_curve.png",
         "BoxR_curve.svg", "BoxR_curve.png", "confusion_matrix.svg", "confusion_matrix.png",
         "confusion_matrix_normalized.svg", "confusion_matrix_normalized.png")


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def sanitize_config(text):
    # Historical Ultralytics YAML contains a machine-specific output path.
    lines = []
    for line in text.splitlines():
        if re.search(r"(^|[ '\"])(/Users/|/home/|/Volumes/|/workspace/|/opt/|[A-Za-z]:\\)", line):
            key = line.split(":", 1)[0]
            lines.append(f"{key}: <local path omitted>")
        else:
            lines.append(line)
    return "\n".join(lines) + "\n"


def archive(source, destination):
    source, destination = Path(source), Path(destination)
    if not source.is_dir():
        raise ValueError(f"Missing run directory: {source}")
    destination.mkdir(parents=True, exist_ok=False)
    copied = []
    for name in ("results.csv", *PLOTS):
        path = source / name
        if path.is_file():
            shutil.copyfile(path, destination / name)
            copied.append(name)
    if (source / "args.yaml").is_file():
        clean = sanitize_config((source / "args.yaml").read_text())
        (destination / "args.yaml").write_text(clean)
        copied.append("args.yaml")
    weights = {}
    for name in ("best.pt", "last.pt"):
        path = source / "weights" / name
        if path.is_file():
            weights[name] = {"sha256": sha256(path), "bytes": path.stat().st_size}
    provenance = {"run_directory_name": source.name, "archived_files": copied,
                  "local_checkpoint_hashes": weights,
                  "note": "Weights, CT images and prediction overlays remain local."}
    (destination / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")
    print(f"Archived {len(copied)} artifacts: {destination}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source")
    p.add_argument("destination")
    a = p.parse_args()
    archive(a.source, a.destination)


if __name__ == "__main__":
    main()
