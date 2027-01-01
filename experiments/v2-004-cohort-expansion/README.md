# V2.4 — Training cohort expansion and paired independent test

**Research question:** Does expanding the training cohort improve lesion-level generalization more than extending training, increasing resolution, or increasing model capacity?

## Acquisition and controlled experiment

120 new LIDC-IDRI patients were selected with seed 43, excluding all 60 previously selected patients (including exclusions). Of these, 96 passed with consensus annotations, two were operational reference-negative, 21 had reader marks without consensus boxes and one had irregular/duplicate slice positions. The 22 review cases remained excluded. Forty new eligible patients were allocated to validation (15) and locked test (25), and 58 added to training. The original 33 training and eight validation patients were retained; all eight original test patients were excluded.

| Partition | Patients | Native axial slices |
|---|---:|---:|
| Training | 91 | 24,024 |
| Validation | 23 (8 original + 15 fresh) | 4,918 |
| New independent test | 25 | 6,971 |

Training used YOLOv8n 2.5D, 640 px, seed 42, batch 4, 20 epochs, and MPS. Longer data epochs also imply more optimizer updates. Training completed in 113.6 minutes; peak validation slice mAP50–95 was 0.26929 at epoch 17 (mAP50 0.51447). V1's AP used a different validation cohort, so it is not a paired comparison.

## Validation-only model selection

At the fixed numerical score threshold 0.10:

| Cohort | V1 matched / total | V2.4 matched / total | V1 FP/scan | V2.4 FP/scan |
|---|---:|---:|---:|---:|
| Original validation (8) | 10/13 | 9/13 | 1.250 | 1.375 |
| Fresh validation (15) | 28/48 | 33/48 | 1.000 | 1.067 |
| Combined validation (23) | 38/61 | 42/61 | 1.087 | 1.174 |

V2.4 was selected before test inference to prioritize sensitivity on fresh and combined validation. V1 at its original threshold was pre-specified as the paired comparator.

## Independent paired test (25 patients, 71 references)

| Metric | V1 | V2.4 |
|---|---:|---:|
| Matched references | 39/71 | 42/71 |
| Missed references | 32 | 29 |
| Unmatched predictions | 38 | 37 |
| Sensitivity | 54.93% | 59.15% |
| Precision | 50.65% | 53.16% |
| Unmatched predictions per scan | 1.52 | 1.48 |

**Observed difference:** +4.23 percentage points sensitivity, three more matched references in aggregate and one fewer unmatched prediction. This is a modest descriptive improvement, not evidence of statistical significance or clinical validity. The earlier V1 test (8/15) used different patients and is not a paired comparison.

| Approximate reference box diameter | V1 | V2.4 |
|---|---:|---:|
| <6 mm | 3/9 (33.3%) | 6/9 (66.7%) |
| 6–<10 mm | 19/33 (57.6%) | 22/33 (66.7%) |
| ≥10 mm | 17/29 (58.6%) | 14/29 (48.3%) |

V2.4 improved smaller size strata but declined for ≥10 mm. These are small, exploratory strata; the model missed 29 of 71 references. No patient-clustered confidence intervals were calculated. The data are a selected subset of one collection, not external clinical validation. Neither test cohort should be used for further tuning.

## Reproduction and artifacts

- [Frozen cohort](cohort-split.json), [selection](cohort-selection.csv), [QC](cohort-qc.csv)
- [Training curves and configuration](run/), [paired validation](validation.json)
- [Pre-test frozen model selection](final-selection.json), [paired independent test](independent-test.json)
- Scripts: `select_cohort.py`, `build_manifest.py`, `audit_cohort.py`, `freeze_v2.py`, `prepare.py --development-only`, `train.py`, `compare_v24.py`, `final_holdout_v2.py`. The test manifest contains local paths and is not redistributed; recreating it on a different machine changes its hash. No weights or scans are published.
