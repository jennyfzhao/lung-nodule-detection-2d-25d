# Final model selection and independent evaluation

**Completed milestone:** The original model selection was frozen and test inference completed on 2026-12-30. See the [archived independent test](../experiments/final-holdout/). The steps below document the protocol, not instructions to rerun or modify the recorded test. The pairwise anatomical error labels were not adjudicated.

The frozen cohort is 33 training, 8 validation and 8 independent test patients. Do not use the test set for choosing models, thresholds, candidate grouping, augmentation, or interpreting error patterns during development.

## 1. Review validation errors locally

Use the saved private review JSON from the paired validation experiment. The contact sheets are private research material and must remain in ignored data/; never commit scans, images, coordinates, or identifiers.

```bash
python review_validation_errors.py
open data/validation_review_25d/index.html
open data/validation_review_25d/review.csv
```

Review the three missed consensus references and ten unmatched candidates at confidence 0.10. Use full axial and neighboring crops to assign exploratory categories where support is visible (possible vessel, pleural-adjacent structure, low contrast, reference/centroid mismatch, other, indeterminate). The cross marks a grouped center, not a box or segmentation. Record uncertainty; no claim of clinical diagnosis, adjudication or malignancy. A reference miss may also reflect grouping or the center-matching rule, not solely a detector failure. Fill the private review CSV; summarize category counts without identifiers or images if appropriate.

## 2. Decide whether to run another experiment

The current candidate is 2.5D at confidence 0.10, matching 10/13 references with 1.25 unmatched predictions per scan in validation (2D: 8/13 and 1.125). Higher strict slice AP was not observed; the grouped results are exploratory with a small cohort. One more controlled experiment could be useful if manual review exposes a specific, testable failure pattern. For example, if misses appear related to small localization, compare a larger input resolution with the same cohort, training budget and input construction. If review instead suggests annotation or grouping mismatch, audit that before altering the detector. Avoid arbitrary tuning and do not inspect test images or predictions.

For a portfolio-ready milestone, it is reasonable to stop model development here and report limitations. Choose this path only after reviewing validation errors and accepting the provisional operating point. If a new model is trained, extend the frozen-selection script and validation comparison for that model rather than using the test set.

## 3. Freeze final selection before test inference

If the decision after review is to prioritize sensitivity at the observed validation burden:

```bash
python final_holdout.py freeze --model context --threshold 0.10 --rationale "Validation-only review: 10/13 matched references at 1.25 unmatched predictions per scan; prioritize sensitivity for this research candidate."
```

This writes a new immutable selection record containing checkpoint SHA-256, frozen split hash, archived validation hash, chosen confidence threshold, evaluation details and rationale. It refuses to overwrite an existing record. Review and commit this record before evaluating the test cohort.

## 4. Run the independent test once

Only after final selection is recorded:

```bash
python final_holdout.py evaluate --device mps --confirm-locked-test
```

The evaluator verifies the selection and artifact hashes, requires exactly the frozen test cohort, and uses only the chosen confidence threshold. The result is saved to data/final_test_results.json; it refuses to overwrite an existing test result. Preserve any result, including negative or disappointing outcomes. This is a heuristic grouped-center-distance metric, not official LUNA16 FROC or clinical validity. Do not tune based on these test results.

## 5. Finish the portfolio record

Archive only the aggregate result JSON under experiments/final-holdout/ after checking it has no patient-level data. Add a short results table comparing the selected validation and independent test performance with counts, sensitivity, precision and unmatched predictions/scan. Report the small cohort, reader-consensus references, center-matching limitations, small object detection challenges and the difference between slice and lesion results. Include original aggregate plots, model provenance, data source, and reproducibility steps. Update the experiment index, main README and project roadmap. Use git status to verify no data, trained checkpoints, patient-level images or private review records are staged. The independent cohort was locked until the explicit evaluation command in step 4; the archived result now completes that milestone.
