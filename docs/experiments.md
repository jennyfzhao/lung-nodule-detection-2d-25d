# Experiment notes

## Reimplementation checks

The phantom is generated with a fixed seed and includes two bounded artificial lesions. Scripted predictions intentionally omit some slices and include a false-positive singleton. This checks geometry and metric accounting without requiring a GPU or medical images.

At thresholds 0.10, 0.25, 0.50 and 0.75 in the synthetic example:
- True positives: 2
- False positives: 1
- False negatives: 0
- Sensitivity: 1.0
- Precision: 0.667
- False positives per scan: 1.0

These are **software sanity-check results, not trained detector results**. The confidence scores are scripted, not calibrated.

## Historical team experiment

The original course project used a small training cohort and reported limited recall and false positives. The original report, metrics, weights and logs are not redistributed. This implementation has not reproduced that experiment.

## Evaluation protocol and completed experiment

The [expanded experiment log](../experiments/README.md) documents the patient-level frozen split, single-class baseline, resampling, 2.5D experiment, and model selection. The [independent test result](../experiments/final-holdout/) reports grouped sensitivity and false positives per scan at the frozen threshold. Patient-clustered confidence intervals and adjudicated error categories remain future work; do not use the recorded test for further threshold selection.
