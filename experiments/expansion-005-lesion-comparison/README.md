# Expansion 005 — paired validation lesion-level comparison

Status: planned; neither validation lesion evaluation has been run yet.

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
