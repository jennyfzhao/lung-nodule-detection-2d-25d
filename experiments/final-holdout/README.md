# Final evaluation — independent patient-level test

**Completed December 30, 2026.** This is an exploratory, research-only held-out evaluation on eight newly eligible LIDC-IDRI patients, not clinical or external validation. The 2.5D checkpoint and confidence threshold (0.10) were recorded in [final-selection.json](../final-selection.json) *before* running test inference. That record contains SHA-256 fingerprints of the local checkpoint, frozen split and archived validation results. The rationale was to prioritize sensitivity based on paired validation.

## Results

| Metric | Selected validation | Independent test |
|---|---:|---:|
| Scans | 8 | 8 |
| Grouped reference lesions | 13 | 15 |
| Matched reference lesions (TP) | 10 | 8 |
| Unmatched predictions (FP) | 10 | 10 |
| Missed reference lesions (FN) | 3 | 7 |
| Sensitivity | 76.92% | 53.33% |
| Precision | 50.00% | 44.44% |
| FP per scan | 1.250 | 1.250 |

![Validation and independent test comparison](validation_test_comparison.svg)

Sensitivity fell by 23.59 percentage points and precision by 5.56 percentage points while the observed FP burden remained unchanged. This is a substantial generalization gap on this small cohort. At the chosen operating point nearly half of test references were missed. Different patient and lesion distributions and chance variation may contribute; the available aggregate counts alone cannot establish a cause. One lesion changes sensitivity by 6.67 percentage points on the test partition.

### Evaluation protocol and interpretation

- The independent test patients were excluded from training and validation. All eligible historical pilot patients were assigned to training only.
- Prediction grouping uses native physical spacing, then greedy one-to-one matching to consensus-derived reference groups within 5 mm center distance. Inference floor 0.05 and evaluated confidence threshold 0.10 were fixed before test inference.
- The metric is grouped-lesion sensitivity and unmatched predictions per scan, not classification accuracy, patient-level diagnostic sensitivity, or the official LUNA16 FROC score. Test slice mAP was not evaluated in this final run.
- No baseline or resampling comparison was performed on the final test set, so the observed 2.5D validation improvement is not evidence of superiority on test.
- No manually adjudicated error categories or patient-level uncertainty intervals are reported. The private validation gallery supplies a review interface; no completed review labels were available to archive.
- The evaluation was performed once after selecting the method. Future refinements must be evaluated on a new independent cohort; do not tune to these results.

## Provenance and reproducibility

The original aggregate [test JSON](test_results.json) is preserved verbatim and checked for consistency against the recorded selection, checkpoint, split hash and validation hash. The [comparison CSV](validation_test_comparison.csv) and the figure are derived from those values. Raw CT data, generated CT images, annotation XML, private candidate coordinates and weights are not included.

See [final evaluation protocol](../../docs/final-validation-plan.md) and [complete experiment record](../README.md). Reproduction requires authorized LIDC-IDRI data and recreation or verified availability of the local checkpoint; the repository does not distribute it.
