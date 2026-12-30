# Lung Nodule AI Research

A reproducible research prototype for chest CT nodule detection, cross-slice candidate aggregation, and human review.

**Status:** independent reimplementation and extension of the 2026 NoduleX team project by Jenny Zhao, Cynthia Zhang, and Trishna Condoor. This repository contains newly implemented code, not the original team's source, trained model, report, or medical images. It is not a clinical product.

## Experiment history

The nine-patient real-data pilot is complete. An additional 50 patients were downloaded and audited; 40 passed the inclusion policy, yielding a frozen 49-patient expanded cohort (33 train / 8 validation / 8 new independent test). The expanded all-slice 20-epoch baseline is complete (selected validation mAP50 = 0.23940); the independent test remains locked. A completed fixed-budget training-only positive resampling experiment performed worse (selected validation mAP50 = 0.18712). Paired lesion validation found 8/13 lesions with 1.125 false positives per scan for the baseline versus 9/13 with 3.625 for resampling at threshold 0.10. Next: test adjacent-slice 2.5D input against the all-slice baseline. In the earlier nine-patient pilot, best validation mAP50 was 0.85606, but held-out test mAP50 was only 0.00191 (one test patient). The gap is a preliminary result, not evidence of clinical performance.

- [Experiment log and original aggregate plots](experiments/README.md)
- [Step-by-step reproducible procedure](docs/reproducibility.md)
- [Pilot results and limitations](docs/pilot-results.md)
- [Frozen cohorts and QC](experiments/cohorts/README.md)

## Research question

Can a lightweight 2D object detector generate useful lung nodule candidates from axial CT slices, and can geometrically linked findings be evaluated at the lesion level rather than only at the image level?

## Pipeline

```mermaid
flowchart LR
  A[De-identified CT] --> B[HU conversion and lung window]
  C[LIDC reader contours] --> D[Consensus boxes]
  B --> E[Patient-level dataset split]
  D --> E
  E --> F[YOLOv8 one-class detector]
  F --> G[Adjacent-slice linking in mm]
  G --> H[Lesion-level evaluation]
  G --> I[Local review demo]
```

| Component | Implementation |
|---|---|
| DICOM ingestion | Select explicit single-frame axial series, sort by physical z position, validate spacing and orientation, apply HU rescale |
| Annotation conversion | LIDC XML contours, overlap-based reader consensus, normalized clipped YOLO labels |
| Dataset split | Reproducible patient-level train/validation/test; retain negative slices |
| Detection | YOLOv8 single-class baseline, configurable device and training budget |
| 3D grouping | Link adjacent candidate boxes using physical centroid distances; rough geometric measurements |
| Evaluation | One-to-one lesion-center matching, sensitivity, precision, false positives per scan |
| Demo | Local Streamlit review of a generated phantom, accept/reject findings, accepted-only view and educational explanations |

## Quick start

Python 3.11 or 3.12 recommended, especially for PyTorch/Ultralytics compatibility.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python evaluate.py
streamlit run app.py --server.address 127.0.0.1
```

The demo does not download data or call external AI services. It uses a generated phantom with two simulated lesions and three scripted candidate findings. Accept or reject findings in the reviewer view, then switch to the accepted-findings view. **The example metrics test software behavior, not clinical model accuracy.**

## Real-data experiment

1. Obtain authorized de-identified data from [TCIA LIDC-IDRI](https://www.cancerimagingarchive.net/collection/lidc-idri/). Respect the dataset terms and attribution requirements; do not commit data to GitHub.
2. Create a private CSV in `data/` with one row per matching CT series and XML annotation file. Use stable pseudonymous patient IDs; multiple series for a patient must share the same ID.

```csv
patient_id,dicom_dir,xml_path,series_uid
patient001,data/patient001/ct,data/patient001/annotations.xml,1.2.3.4
```

The row is an illustrative schema only, not a real study or UID. At least three unique patients are needed for the split; a much larger cohort is essential for meaningful evaluation.

3. Prepare and train:

```bash
pip install -r requirements-ml.txt
python prepare.py data/manifest.csv data/yolo --seed 42
python train.py data/yolo/data.yaml --device cpu --epochs 50 --batch 4
```

Use a suitable GPU for substantial training. The default pretrained weights may be downloaded by Ultralytics on first use; specify a local checkpoint to avoid it. Check upstream licensing before distributing model weights or derivative software. Record the exact Python/package versions, dataset version, split, hyperparameters and checkpoint. Dataset export refuses to overwrite an existing output directory.

4. Create a test-only manifest from the frozen `data/yolo/split.json`, after selecting/tuning the method on validation data only. Evaluate:

```bash
python evaluate.py --manifest data/test.csv --weights runs/nodule_detector/weights/best.pt --device cpu
```

The ingestion, annotation matching, training and held-out evaluation were exercised on the small LIDC pilot. Clinical validity is not established; see the experimental record for limitations. The current UI is phantom-only; it is not a real patient viewer.

## Results and limitations

See [experiment notes](docs/experiments.md) and the [improvement roadmap](docs/roadmap.md).

- No original weights, split or raw training logs were available; historical metrics are not reproduced.
- The original project specified texture classes and proposed metadata-enhanced malignancy prediction. This reconstruction starts with one detection class, avoiding confusing nodule appearance with malignancy. No risk labels or malignancy probabilities are emitted.
- Native axial spacing is retained rather than interpolating images and annotations to an isotropic grid, limiting resampling-related coordinate errors. Oblique, multiframe and irregular studies require additional support.
- Consensus matching and greedy linking are heuristic baselines and may merge neighboring lesions or split one lesion. Volume is a rough ellipsoid estimate, not a segmented volume.
- FROC points are a simplified center-distance evaluation, not a claim of compliance with the official LUNA16 challenge.
- No medical advice, diagnostic classification or patient data upload. Use the prototype only for educational and research purposes.

## References

- Armato SG III et al. (2011). The Lung Image Database Consortium (LIDC) and Image Database Resource Initiative (IDRI): a completed reference database of lung nodules on CT scans. *Medical Physics*, 38(2), 915–931. DOI: 10.1118/1.3528204.
- Armato III et al. (2015). Data From LIDC-IDRI [Data set]. The Cancer Imaging Archive. DOI: 10.7937/K9/TCIA.2015.LO9QL9SX.
- [LIDC-IDRI collection (TCIA)](https://www.cancerimagingarchive.net/collection/lidc-idri/)
- [Ultralytics YOLO documentation](https://docs.ultralytics.com/)
- [LUNA16 evaluation context](https://luna16.grand-challenge.org/)
