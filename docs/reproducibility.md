# Reproduce the research workflow

The recorded results are from real LIDC-IDRI CT data in a small exploratory pilot. The original NoduleX course report and weights are not part of this reconstruction. All results, including failures, are tracked in the [experiment log](../experiments/README.md).

## 1. Environment

Use Python 3.11.18 (pilot) or a compatible 3.11/3.12 version.

```bash
git clone https://github.com/jennyfzhao/lung-nodule-detection.git
cd lung-nodule-detection
conda create -n lung-nodule python=3.11 -y
conda activate lung-nodule
python -m pip install -r requirements-ml.txt
python -m pytest -q
```

For exact historical versions on the same supported platform, see [pilot environment freeze](../experiments/environment/pilot-training-requirements.txt) (recorded after training in the unchanged training environment). Cross-platform PyTorch wheels and MPS behavior may differ. Record `python --version`, `pip freeze`, hardware/device, and repository commit when running an experiment.

Separately install IDC download tooling:

```bash
conda create -n idc-download python=3.11 -y
conda activate idc-download
pip install idc-index==0.14.0 idc-index-data==26.0.0
```

The download environment freeze is [here](../experiments/environment/idc-download-requirements.txt). Obtain data from the [TCIA LIDC-IDRI collection](https://www.cancerimagingarchive.net/collection/lidc-idri/) and follow its terms and citation requirements. Download and extract LIDC-XML-only.zip to `data/annotations/`. The original machine used a separate Downloads folder; examples use paths relative to the project. Data stays ignored by Git.

## 2. Retrieve the original cohort using frozen identities

```bash
python select_cohort.py download \
  --selection experiments/cohorts/pilot_selection.csv \
  --destination data/dicom
conda activate lung-nodule
python build_manifest.py --dicom data/dicom --annotations data/annotations \
  --selection experiments/cohorts/pilot_selection.csv --output data/manifest.csv
python build_manifest.py --dicom data/dicom --annotations data/annotations \
  --selection experiments/cohorts/pilot_selection.csv \
  --split-file experiments/cohorts/pilot_split.json \
  --partition train val test --output data/manifest_pilot.csv
python build_manifest.py --dicom data/dicom --annotations data/annotations \
  --selection experiments/cohorts/pilot_selection.csv \
  --split-file experiments/cohorts/pilot_split.json \
  --partition test --output data/test.csv
```

The download is one CT series per patient. The manifest tool requires unique series directories and XML matches. The original 10-patient cohort was checked for SOP-instance and axial-position alignment; patient 0009 was excluded from the training pilot for annotation review (not a confirmed negative case). Review the [recorded QC](../experiments/cohorts/pilot_annotation_qc.csv) and visual overlays before training. No image-level samples should enter multiple patient partitions.

## 3. Prepare the exact pilot split

```bash
python prepare.py data/manifest_pilot.csv data/yolo \
  --seed 42 --split-file experiments/cohorts/pilot_split.json
```

Expected: train 7 patients / 1,222 slices; val 1 / 133; test 1 / 241. Preserve empty-label/background slices. Native axial geometry is retained; YOLO resizes inputs to 640. The script creates a fresh output directory and refuses to overwrite it. The annotation method is an overlap-based two-reader heuristic, not a validated segmentation consensus.

## 4. Train the initial experiments

```bash
python train.py data/yolo/data.yaml --device mps --epochs 1 --batch 4 --name pilot_smoke_repro
python train.py data/yolo/data.yaml --device mps --epochs 20 --batch 4 --name pilot_baseline_repro
```

Use `--device cpu` or `--device 0` (CUDA GPU) where appropriate; record the change. Both runs start from pretrained YOLOv8n initialization, not from the preceding run. The original names were `nodule_detector` and `nodule_detector-2`. Use the actual output directory printed by Ultralytics; do not assume a path across versions. Save the exact dataset, split, seed, package versions, config, runtime, and checkpoint hash, not the checkpoint itself. Model weights may be downloaded from the upstream package on first use; observe licensing restrictions. Seeded MPS operations can be nondeterministic.

## 5. Held-out evaluation

Set `RUN` to the actual 20-epoch output directory (example is the recorded software's layout):

```bash
RUN=runs/detect/runs/pilot_baseline_repro
yolo detect val model="$RUN/weights/best.pt" data=data/yolo/data.yaml \
  split=test device=mps batch=4 imgsz=640 name=pilot_test_repro
python evaluate.py --manifest data/test.csv --weights "$RUN/weights/best.pt" \
  --device mps | tee data/pilot_lesion_metrics.txt
```

Record slice metrics and lesion metrics separately. The grouped evaluation uses fixed center-distance matching and simplified FROC points; it is not official LUNA16. The pilot test is already known, so rerunning it verifies software rather than supplying a new independent test.

## 6. Archive and log each run

```bash
python archive_run.py "$RUN" experiments/repro-baseline-001
```

Use a new destination name per run. Only aggregate plot/metric files, sanitized settings and checkpoint hash metadata are included. No weight files or CT images are copied. For a held-out validation run, record the terminal numerical outputs with their displayed precision and append a summary README. Update `experiments/index.csv` with experiment ID, date, status, split, settings and measured values. Include failed runs; leave unavailable metrics blank rather than entering zero.

## 7. Expansion experiment (current status)

The [50-patient selection](../experiments/cohorts/expansion_selection.csv) is frozen; all 50 downloads and the annotation audit have completed on the original machine. Reproduce selection using:

```bash
conda activate idc-download
python select_cohort.py select --annotations data/annotations \
  --existing-manifest data/manifest.csv --count 50 --seed 42 \
  --output data/expansion_selection.csv
```

For actual download, use the committed frozen CSV rather than resampling from a potentially updated IDC index:

```bash
python select_cohort.py download \
  --selection experiments/cohorts/expansion_selection.csv \
  --destination data/dicom_expanded
```

## 8. Reproduce expanded audit and split

```bash
conda activate lung-nodule
python build_manifest.py --dicom data/dicom_expanded --annotations data/annotations \
  --selection experiments/cohorts/expansion_selection.csv --output data/manifest_expanded.csv
python audit_cohort.py --manifest data/manifest_expanded.csv --output data/expanded_qc.csv
python freeze_expansion.py --pilot-manifest data/manifest_pilot.csv \
  --expanded-manifest data/manifest_expanded.csv --qc data/expanded_qc.csv \
  --output-dir data/expanded_cohort --seed 42
python prepare.py data/expanded_cohort/manifest.csv data/yolo_expanded \
  --split-file experiments/cohorts/expanded_split.json
```

Compare reproduced counts/split membership against the [audit](../experiments/cohorts/expansion_qc.csv) and [frozen split](../experiments/cohorts/expanded_split.json). The expected split is 33/8/8 patients, 8,000/1,947/1,683 slices. Nine prior pilot cases are assigned only to training; the fresh test and validation sets use newly eligible patients. Cases with unresolved reference marks or mismatches are excluded pending review; the selected cohort is not representative of all LIDC patients.

## 9. Expanded all-slice baseline (completed)

```bash
python train.py data/yolo_expanded/data.yaml --device mps --epochs 20 --batch 4 --name expanded_baseline
python archive_run.py runs/detect/runs/expanded_baseline experiments/repro-expanded-baseline
```

See the actual [baseline record](../experiments/expansion-003-baseline/). The original run did not perform a separate expanded smoke test. Inspect validation results only for selecting changes. At this stage the independent test was locked; the baseline was not evaluated on it.

## 10. Fixed-budget training-slice resampling (complete)

```bash
python balance_dataset.py data/yolo_expanded data/yolo_expanded_balanced --positive-fraction .25 --seed 42
python train.py data/yolo_expanded_balanced/data.yaml --device mps --epochs 20 --batch 4 --name expanded_balanced
```

See [sampling protocol](../experiments/expansion-004-sampling/). Keep the patient split and held-out image/label pairs unchanged. Compare both models on validation only; select the final model and operating threshold before independent test evaluation. Archive the new run separately: `python archive_run.py runs/detect/runs/expanded_balanced experiments/repro-expanded-balanced`. See the recorded outcome: slice AP decreased relative to the all-slice baseline.

## 11. Paired grouped-lesion validation (complete)

Follow the [paired validation protocol](../experiments/expansion-005-lesion-comparison/) to evaluate the two best checkpoints on the same eight scans at fixed confidence thresholds. Preserve the JSON outputs and report sensitivity and false positives per scan. Keep the independent test locked until model and operating point are selected.

## 12. Adjacent-slice 2.5D detection (training and paired validation complete)

Follow the [2.5D experiment protocol](../experiments/expansion-006-context/) to generate, verify, train and evaluate three-channel adjacent-slice inputs without changing patient membership or central-slice labels. Use the explicit `--input-mode 2.5d` for preparation, training and lesion evaluation. The real training run is archived under the linked experiment. Run `python validation_error_analysis.py --device mps --output data/paired_validation_errors.json --private-review data/paired_validation_review.json` for paired lesion-level evaluation and exploratory diameter strata. The aggregate validation output is archived in the linked experiment. Keep private review records local; do not tune on the independent test. Freeze model and threshold before test evaluation.

## 13. Final validation review and independent evaluation

The [final validation plan](final-validation-plan.md) records the procedure. The final selection and [independent test result](../experiments/final-holdout/) are now archived. The final test must no longer be treated as an untouched development resource; do not tune based on it.

## Citation

Armato III et al. (2015). Data From LIDC-IDRI [Data set]. The Cancer Imaging Archive. https://doi.org/10.7937/K9/TCIA.2015.LO9QL9SX.
