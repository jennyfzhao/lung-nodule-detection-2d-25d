# Expansion 005 — paired validation lesion-level comparison

Status: complete (2026-12-30).

**Question:** Does the 25% positive-slice resampling strategy improve scan-level lesion sensitivity at a comparable false-positive burden, despite worse slice-level AP?

Use the frozen eight-patient validation manifest for both best checkpoints, not the test manifest. Both runs use the same grouping logic, reference annotations, one-to-one center-distance matching (5 mm) and confidence thresholds (0.10, 0.25, 0.50, 0.75). This is an exploratory grouped-lesion evaluation, not the official LUNA16 FROC protocol. Record true positives, false positives, false negatives, sensitivity, precision and false positives per scan. Compare sensitivity versus false positives per scan rather than treating the highest confidence threshold as inherently best. Select a model and operating point using validation only; if neither model is promising, conduct further controlled experiments before unlocking the independent test.

From the project directory in the lung-nodule environment:

```bash
python evaluate.py --manifest data/expanded_cohort/val.csv \
  --weights runs/detect/runs/expanded_baseline/weights/best.pt --device mps \
  | tee data/expanded_baseline_val_lesions.json

python evaluate.py --manifest data/expanded_cohort/val.csv \
  --weights runs/detect/runs/expanded_balanced/weights/best.pt --device mps \
  | tee data/expanded_balanced_val_lesions.json
```

Verify each command completes and emits valid JSON before archiving aggregate outputs. The raw manifest and CT data remain local. Report reference lesion counts and evaluation results separately from slice-level metrics. No independent test results are to be recorded until the model and operating threshold are frozen.

## Actual results

Both local JSON outputs were verified and archived unchanged. There were eight validation scans and 13 grouped reference lesions. Neither independent test evaluation has been run.

| Model | Threshold | TP | FP | FN | Sensitivity | Precision | FP/scan |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 0.10 | 8 | 9 | 5 | 61.54% | 47.06% | 1.125 |
| Baseline | 0.25 | 5 | 3 | 8 | 38.46% | 62.50% | 0.375 |
| Baseline | 0.50 | 3 | 1 | 10 | 23.08% | 75.00% | 0.125 |
| Baseline | 0.75 | 2 | 0 | 11 | 15.38% | 100.00% | 0 |
| Balanced | 0.10 | 9 | 29 | 4 | 69.23% | 23.68% | 3.625 |
| Balanced | 0.25 | 7 | 16 | 6 | 53.85% | 30.43% | 2.000 |
| Balanced | 0.50 | 5 | 4 | 8 | 38.46% | 55.56% | 0.500 |
| Balanced | 0.75 | 1 | 0 | 12 | 7.69% | 100.00% | 0 |

At 0.10, resampling recovered one additional lesion at the cost of 20 additional false detections. At equal observed sensitivity (5/13), baseline threshold 0.25 gives fewer false positives (3 vs 4) than balanced threshold 0.50. At the observed operating points, the all-slice baseline offers a stronger trade-off; 0.10 is a useful **provisional validation reference**, not a frozen final threshold. Confidence scores are not calibrated across models, and only four thresholds and 13 reference lesions are available. One lesion changes sensitivity by 7.69 percentage points. This is neither statistical evidence of superiority nor a clinically validated result. Grouping and center-distance matching are heuristic, and the annotations are reader-consensus-derived rather than clinical truth.

Retain the 2D all-slice baseline for the next [2.5D experiment](../expansion-006-context/). Keep test data locked.

- [Original baseline JSON](baseline.json)
- [Original balanced JSON](balanced.json)
- [Combined metric table](comparison.csv)
