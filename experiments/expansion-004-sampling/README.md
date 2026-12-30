# Expansion 004 — fixed-budget positive-slice resampling

Status: complete (2026-12-30).

**Hypothesis:** Increasing the proportion of positive training slices may improve recall and validation AP compared with the all-slice baseline, at the possible expense of false positives.

Keep the same frozen patients, model initialization, image size, epochs, batch size, seed and number of training samples per epoch. Modify only training-slice exposure: retain every one of the 471 positive sources; replicate them fairly to 2,000 training samples and select 6,000 of the 7,529 negative sources without replacement, using seed 42. Total = 8,000 samples, 25% positive; 6,471 distinct original training slices. The baseline had 5.8875% positive samples. This is a joint positive oversampling/negative subsampling intervention, not an isolated test of either component.

The validation and test image/label names and contents are unchanged. No holdout slices are resampled or used for training. Files are linked or copied locally and must be treated as read-only. Record the manifest SHA-256 in [sampling_summary.json](sampling_summary.json).

```bash
python balance_dataset.py data/yolo_expanded data/yolo_expanded_balanced --positive-fraction .25 --seed 42
python train.py data/yolo_expanded_balanced/data.yaml --device mps --epochs 20 --batch 4 --name expanded_balanced
```

After training, compare the models on the **same eight validation patients**, including mAP50, mAP50–95, precision, recall, and grouped-lesion sensitivity/false positives per scan. Keep the new test set locked until the selected model and threshold are fixed. See the results and next evaluation below.

## Actual outcome

Training completed in 2,751.44 seconds (45.86 minutes) on Apple M5 Pro MPS, with Python 3.11.18, torch 2.16.0 and Ultralytics 8.4.267. Both models used fresh YOLOv8n pretrained initialization, 640-pixel inputs, batch size 4 and seed 42. The same 1,947 validation slices, 104 reference boxes and eight validation patients were retained.

| Validation metric | All-slice baseline (epoch 19) | Resampled (epoch 10) | Change (percentage points) |
|---|---:|---:|---:|
| Precision | 0.33451 | 0.28132 | -5.32 |
| Recall | 0.24167 | 0.23077 | -1.09 |
| mAP50 | 0.23940 | 0.18712 | -5.23 |
| mAP50–95 | 0.12936 | 0.09479 | -3.46 |

Values are from the original epoch CSVs at the checkpoints selected by validation mAP50–95. The balanced run peaked at epoch 10 on both AP measures. Final checkpoint revalidation displayed approximately 0.282 precision, 0.231 recall, 0.187 mAP50 and 0.0949 mAP50–95. At epoch 20, precision reached 0.67970 while recall fell to 0.10577; mAP50 and mAP50–95 fell to 0.11786 and 0.05644. Higher end-of-run precision did not mean better overall detection.

The hypothesis that this 25% positive-sample intervention improves slice-level recall/AP is not supported by this run. Repeated positive slices and reduced unique negative coverage may contribute to the poorer generalization; the experiment does not isolate those effects. One seed per strategy and the MPS nondeterminism warning limit conclusions about reproducibility and causation.

**Next:** Compare both selected checkpoints at fixed confidence thresholds using the same validation scans, then determine whether further development is needed. Keep the fresh independent test locked. See [validation comparison protocol](../expansion-005-lesion-comparison/).

[Original per-epoch metrics](run/results.csv) · [Configuration](run/args.yaml) · [Checkpoint fingerprints](run/provenance.json)

![Resampled training curves](run/results.svg)
