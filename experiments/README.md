# Experiment log

This is a chronological record of actual runs and planned work. Metrics are exploratory and apply to the stated data partition, not to clinical performance. Raw DICOM files, XML files, generated slice images, prediction overlays, checkpoints and machine-specific manifests remain local.

| ID | Date | Status | Experiment | Result |
|---|---|---|---|---|
| [pilot-001](pilot-001-smoke/) | 2026-12-30 | Complete | One-epoch training smoke test | Pipeline worked; validation mAP50 = 0 |
| [pilot-002](pilot-002-baseline/) | 2026-12-30 | Complete | 20-epoch YOLOv8n baseline | Best validation mAP50 = 0.85606 (epoch 13) |
| [pilot-003](pilot-003-heldout/) | 2026-12-30 | Complete | Held-out pilot slice and lesion evaluation | Test mAP50 = 0.00191; 0/1 reference lesions matched |
| [expansion-001](cohorts/expansion_selection.csv) | 2026-12-30 | Downloaded; audited | 50 new uniquely matched CT series | 40 eligible; 10 need annotation review |
| [expansion-002](cohorts/expanded_split.json) | 2026-12-30 | Prepared; verified | 49 total included patients; fresh validation and test | 33 train / 8 val / 8 test |
| [expansion-003](expansion-003-baseline/) | 2026-12-30 | Complete | Expanded all-slice 20-epoch baseline | Best selected validation mAP50–95 = 0.12936; validation only |
| [expansion-004](expansion-004-sampling/) | 2026-12-30 | Complete | Train-only 25% positive resampling | Selected validation mAP50–95 = 0.09479; lower than baseline |
| [expansion-005](expansion-005-lesion-comparison/) | 2026-12-30 | Complete | Paired grouped-lesion validation | Baseline 8/13 at 1.125 FP/scan; balanced 9/13 at 3.625 FP/scan (threshold 0.10) |
| [expansion-006](expansion-006-context/) | 2026-12-30 | Complete | 2.5D adjacent-slice input | 10/13 lesions matched at 1.250 FP/scan versus 8/13 at 1.125 for 2D (threshold 0.10); validation only |

| [expansion-007](final-holdout/) | 2026-12-30 | Complete | Frozen 2.5D independent test | 8/15 matched (53.33% sensitivity); 1.25 FP/scan |

| [V2.1](v2-001-extended-training/) | 2026-12-31 | Complete | 50 epochs | 8/13 original validation references |
| [V2.2](v2-002-higher-resolution/) | 2026-12-31 | Complete | 1024 px | 9/13 original validation references |
| [V2.3](v2-003-yolov8s/) | 2026-12-31 | Complete | Larger model capacity | 9/13 original validation references |
| [V2.4](v2-004-cohort-expansion/) | 2027-01-01 | Complete | 91 training patients; paired new independent test | 42/71 vs V1 39/71, 1.48 vs 1.52 FP/scan |

See the [step-by-step research journey](../docs/research-journey.md) for the motivation, methods, measured results, and decision at each stage. For background, read the [original coauthored NoduleX report and attribution](../docs/original-project/).

## Key findings

The high one-patient validation score did not generalize to the independent pilot test patient. The result motivates a larger cohort with more stable validation and a fresh independent test. The pilot test is now exploratory and must not be used for parameter tuning. The expanded all-slice baseline achieved selected validation mAP50 = 0.23940 with 8 validation patients; the fresh test was not evaluated for this baseline. The 25% positive-sample resampling run achieved selected validation mAP50 = 0.18712 and mAP50–95 = 0.09479, below the all-slice baseline on the same validation patients. Paired lesion validation found that resampling increased sensitivity at threshold 0.10 from 8/13 to 9/13 but increased false positives from 9 to 29. 2.5D input improved selected mAP50 (+0.02906) but slightly reduced mAP50–95 (−0.00260) relative to 2D all-slice. Paired grouped-lesion validation at 0.10 showed 10/13 matched references for 2.5D versus 8/13 for 2D, with one additional unmatched prediction over eight scans. The 2.5D checkpoint and 0.10 threshold were then frozen; the final test matched 8/15 references with 1.25 FP/scan, revealing a 23.59-point sensitivity drop relative to validation. The final test results must not be used for tuning.

![Validation training curves, original 20-epoch run](pilot-002-baseline/results.svg)

![Expanded baseline training curves](expansion-003-baseline/results.svg)

![Expanded resampled training curves](expansion-004-sampling/run/results.svg)

![2.5D training curves](expansion-006-context/run/results.svg)

![Paired grouped-lesion validation trade-off](expansion-006-context/lesion_tradeoff.svg)

![Final validation versus test comparison](final-holdout/validation_test_comparison.svg)

![Held-out slice precision-recall, original test run](pilot-003-heldout/BoxPR_curve.svg)

- [Expanded cohort QC and inclusion decisions](../docs/expanded-cohort.md)
- [Pilot results, limitations and interpretation](../docs/pilot-results.md)
- [Reproducible procedure and next experiment](../docs/reproducibility.md)
- [Machine-readable experiment index](index.csv)
- [Frozen cohort and quality-control records](cohorts/)
- [Recorded environment versions](environment/)

## Archive conventions

Each completed training run has its original aggregate loss/metric CSV, aggregate curves and confusion matrices, a sanitized Ultralytics configuration, and SHA-256 fingerprints of the checkpoints retained locally. The held-out run did not emit a numerical CSV, so its slice metrics and grouped-lesion metrics were transcribed from the user's terminal output; its figures are original artifacts. Do not treat blank metrics as zero.

Name each subsequent run uniquely, preserve its cohort/split, use `archive_run.py` to copy only aggregate artifacts, record the question and actual outcome, and update this index. Keep failed or negative experiments. Do not publish any weights or patient-level images without separate review.
