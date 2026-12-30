# Expansion 004 — fixed-budget positive-slice resampling

Status: dataset prepared and verified, training pending.

**Hypothesis:** Increasing the proportion of positive training slices may improve recall and validation AP compared with the all-slice baseline, at the possible expense of false positives.

Keep the same frozen patients, model initialization, image size, epochs, batch size, seed and number of training samples per epoch. Modify only training-slice exposure: retain every one of the 471 positive sources; replicate them fairly to 2,000 training samples and select 6,000 of the 7,529 negative sources without replacement, using seed 42. Total = 8,000 samples, 25% positive; 6,471 distinct original training slices. The baseline had 5.8875% positive samples. This is a joint positive oversampling/negative subsampling intervention, not an isolated test of either component.

The validation and test image/label names and contents are unchanged. No holdout slices are resampled or used for training. Files are linked or copied locally and must be treated as read-only. Record the manifest SHA-256 in [sampling_summary.json](sampling_summary.json).

```bash
python balance_dataset.py data/yolo_expanded data/yolo_expanded_balanced --positive-fraction .25 --seed 42
python train.py data/yolo_expanded_balanced/data.yaml --device mps --epochs 20 --batch 4 --name expanded_balanced
```

After training, compare the models on the **same eight validation patients**, including mAP50, mAP50–95, precision, recall, and grouped-lesion sensitivity/false positives per scan. Keep the new test set locked until the selected model and threshold are fixed. Results pending.
