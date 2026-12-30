# Expansion 006 — adjacent-slice 2.5D input

Status: **dataset preparation, verification, 20-epoch training and slice-level validation complete (2026-12-30).** Paired grouped-lesion validation is complete; the subsequent independent test of the frozen selection is documented in [final-holdout](../final-holdout/).

**Hypothesis:** Adjacent-slice context can help distinguish a nodule from structures that look similar in one slice, improving sensitivity at comparable false-positive burden. This is 2.5D input to a 2D YOLOv8n, not a 3D CNN.

For center slice z, encode windowed HU values from z-1, z and z+1 in R, G and B respectively. Repeat the closest available slice at volume boundaries. No cross-patient context; preserve native spacing (neighbor distances vary by scan), original central-slice boxes, all 8,000 training samples and the frozen 33/8/8 patient split. The same deterministic split, model initialization, 20 epochs, image size 640, batch 4 and seed 42 are retained. Hue/saturation augmentation and channel reversal are disabled for the 2.5D run because channels have anatomical meaning; this is a deliberate augmentation difference from the 2D baseline. Brightness augmentation remains enabled. Inference converts RGB to BGR for the Ultralytics ndarray API, so the network receives the same channel order used in training.

```bash
python prepare.py data/expanded_cohort/manifest.csv data/yolo_expanded_25d \
  --split-file experiments/cohorts/expanded_split.json --input-mode 2.5d

python verify_context.py data/yolo_expanded data/yolo_expanded_25d

python train.py data/yolo_expanded_25d/data.yaml --device mps --epochs 20 \
  --batch 4 --name expanded_25d --input-mode 2.5d

python evaluate.py --manifest data/expanded_cohort/val.csv \
  --weights runs/detect/runs/expanded_25d/weights/best.pt --device mps \
  --input-mode 2.5d | tee data/expanded_25d_val_lesions.json
```

Verification must match filenames, split membership, image-label pairs, exact labels and the channel content of every transformed training and validation image against the original axial PNGs. Test labels/filenames remain unchanged; no test inference is run. Expected 8,000/1,947/1,683 images by partition. Compare selected validation checkpoint AP and the observed lesion sensitivity–FP/scan points against expansion-003/005. At 0.10 the baseline found 8/13 reference lesions with 1.125 FP/scan. As no threshold is finalized, compare the full set of four sampled operating points. Do not unlock the independent test until model/threshold selection is finalized. If context fails to improve results, document that outcome and investigate annotation errors, small-lesion performance or additional training diversity.

Unit tests check RGB channels, boundary repetition and BGR inference encoding.

## Actual results

All 8,000 training and 1,947 validation images passed exact RGB neighbor-channel and central-label checks; 1,683 test image/label names and label contents matched without inspection of test pixels. See [verification](context_verification.json). Training ran for 20 epochs (2,377.89 s; 39.63 min). The archived configuration confirms the same seed, epochs, batch and resolution, with hue and saturation disabled for 2.5D.

| Model | Selected epoch | Precision | Recall | mAP@50 | mAP@50–95 |
|---|---:|---:|---:|---:|---:|
| 2D all-slice | 19 | 0.33451 | 0.24167 | 0.23940 | 0.12936 |
| 2D resampling | 10 | 0.28132 | 0.23077 | 0.18712 | 0.09479 |
| 2.5D all-slice | 18 | 0.52050 | 0.29808 | 0.26846 | 0.12676 |

Selected epochs maximize validation mAP@50–95 in the training CSV. The 2.5D checkpoint was revalidated by the training process, displaying rounded precision 0.490, recall 0.298, mAP@50 0.268 and mAP@50–95 0.127. The CSV epoch and terminal revalidation are distinct recorded evaluations. Peak mAP@50 was 0.27011 at epoch 16; final epoch mAP@50 was 0.26399.

Compared with all-slice 2D, 2.5D increased mAP@50 by 0.02906 (+2.91 percentage points), but decreased mAP@50–95 by 0.00260 (−0.26 percentage points). It increased precision and recall at the reported operating points, not necessarily at a shared confidence threshold. The stricter localization metric did not improve, so this is mixed evidence rather than a definitive win. Both training and inference context changed; the augmentation differences are a confounder.

![2.5D training curves](run/results.svg)

![2.5D slice precision-recall curve](run/BoxPR_curve.svg)

### Exploratory error audit

| Model | Matched boxes | Unmatched predictions | Unmatched reference boxes |
|---|---:|---:|---:|
| 2D all-slice | 77 | 3011 | 27 |
| 2D resampling | 73 | 3902 | 31 |
| 2.5D all-slice | 65 | 2088 | 39 |

These counts were read from the archived detector confusion matrices. They are slice-box counts at the plot's configured operating point, not patient- or lesion-level counts and not the same operating point as precision/recall in the training CSV. No background true-negative count is shown. 2.5D yielded fewer unmatched predictions but more unmatched reference boxes at the plotted operating point.

![2.5D confusion matrix](run/confusion_matrix.svg)

- Training: 471/8,000 positive slices (5.89%), 495 reference boxes.
- Validation: 103/1,947 positive slices (5.29%), 104 reference boxes.
- Among validation boxes, 85/104 (81.73%) have a longest side of at most 5% of the image width/height; the median longest normalized side is 2.88%. This suggests that small-object localization is a useful hypothesis to test, not proof of which lesions were missed.
- Slice-box counts include multiple views of a single lesion and do not represent unique nodules. The normalized box dimensions are not physical diameters.
- Anatomic false-positive categories (vessels, pleura, and other structures) require local visual review; no categories were inferred from an aggregate plot.

### Paired validation-only procedure

Run the new paired error-analysis script in the original project and the existing local ML environment. It enforces the frozen validation membership, evaluates both best checkpoints using the existing grouping and center-distance protocol, and adds exploratory sensitivity by approximate reference diameter. Optional private review JSON contains the scan index and error coordinates for manual review; do not commit it.

```bash
python validation_error_analysis.py --device mps \
  --output data/paired_validation_errors.json \
  --private-review data/paired_validation_review.json
```

The script has synthetic tests for split enforcement, duplicate predictions, and size-stratified matching. Real paired inference was completed locally on all eight validation scans on 2026-12-30. The original aggregate JSON was verified against the recorded scan/reference counts and size-stratum totals. No patient-level coordinates or images are archived.

### Grouped-lesion results

| Confidence | 2D TP / FP / FN | 2D sensitivity | 2D FP/scan | 2.5D TP / FP / FN | 2.5D sensitivity | 2.5D FP/scan |
|---:|---|---:|---:|---|---:|---:|
| 0.10 | 8 / 9 / 5 | 61.54% | 1.125 | 10 / 10 / 3 | 76.92% | 1.250 |
| 0.25 | 5 / 3 / 8 | 38.46% | 0.375 | 6 / 5 / 7 | 46.15% | 0.625 |
| 0.50 | 3 / 1 / 10 | 23.08% | 0.125 | 4 / 2 / 9 | 30.77% | 0.250 |
| 0.75 | 2 / 0 / 11 | 15.38% | 0 | 3 / 0 / 10 | 23.08% | 0 |

![Validation lesion sensitivity versus false positives per scan](lesion_tradeoff.svg)

At 0.10, 2.5D matched two additional reference lesions in aggregate, with one additional unmatched prediction (0.125 FP/scan); sensitivity increased by 15.38 percentage points. The size-stratified counts indicate net gains in the <6 mm and 6–<10 mm strata, but not the >=10 mm stratum. This does not prove the same lesions were detected by both models. At 0.75, 2.5D matched one additional lesion at zero observed unmatched predictions, but sensitivity remained low.

| Approximate reference diameter at threshold 0.10 | Reference count | 2D matched | 2.5D matched |
|---|---:|---:|---:|
| <6 mm | 2 | 0/2 (0%) | 1/2 (50%) |
| 6–<10 mm | 5 | 4/5 (80%) | 5/5 (100%) |
| >=10 mm | 6 | 4/6 (66.7%) | 4/6 (66.7%) |

Diameter denotes largest in-plane reference box side, not a clinical measurement. Counts are small, with one lesion changing overall sensitivity by 7.69 percentage points. These are heuristic grouped center-distance matches, not official LUNA16 results; the model is not validated for clinical use.

**Validation-based model choice:** At the selection stage, 2.5D at 0.10 was a reasonable candidate if the research objective prioritizes sensitivity at approximately 1.25 unmatched predictions per scan on this validation cohort. At the four sampled operating points 2.5D improves sensitivity but typically increases false positives. Scores are not necessarily calibrated across models. This validation result is not statistical evidence of superiority. The checkpoint and threshold were subsequently frozen and the independent evaluation was completed; see [final-holdout](../final-holdout/).

- [Original paired aggregate JSON](paired_validation_errors.json)
- [Operating-point CSV](lesion_comparison.csv)
- [Size-stratified counts CSV](size_strata.csv)

- [Comparison CSV](slice_comparison.csv)
- [Label audit CSV](label_audit.csv)
- [Original training CSV](run/results.csv)
- [Sanitized run configuration](run/args.yaml)
- [Checkpoint fingerprints](run/provenance.json)

