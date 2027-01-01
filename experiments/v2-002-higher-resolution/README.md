# V2.2: higher network input resolution (completed)

Compare 1024-pixel network input against the original 640-pixel, 20-epoch 2.5D YOLOv8n model. Use the same prepared train/validation cohort, batch four, seed 42, starting weights, device and early stopping patience 15. Native CT images remain unchanged; upsampling does not add anatomical detail. If MPS memory is insufficient, document a smaller batch and treat it as a modified comparison rather than an isolated resolution experiment.

```bash
python train.py data/yolo_expanded_25d/data.yaml --weights yolov8n.pt --device mps --epochs 20 --batch 4 --imgsz 1024 --name expanded_25d_v22 --input-mode 2.5d
python evaluate.py --manifest data/expanded_cohort/val.csv --validation-split experiments/cohorts/expanded_split.json --weights runs/detect/runs/expanded_25d_v22/weights/best.pt --device mps --input-mode 2.5d --imgsz 1024 | tee data/expanded_25d_v22_val_lesions.json
python archive_run.py runs/detect/runs/expanded_25d_v22 experiments/v2-002-higher-resolution/run
cp data/expanded_25d_v22_val_lesions.json experiments/v2-002-higher-resolution/validation.json
```

## Results

Completed 20 epochs in approximately 84.2 minutes. The peak validation slice mAP@50–95 was 0.11589 at epoch 19 (mAP@50 0.23414 at the same epoch). At the original numerical confidence threshold 0.10:

| Metric | V1 (640) | V2.2 (1024) |
|---|---:|---:|
| Matched references | 10/13 | 9/13 |
| Sensitivity | 76.92% | 69.23% |
| Precision | 50.00% | 42.86% |
| Unmatched predictions per scan | 1.25 | 1.50 |
| Matched <6 mm | 1/2 | 1/2 |
| Matched 6–<10 mm | 5/5 | 5/5 |
| Matched ≥10 mm | 4/6 | 3/6 |

At 0.25, V2.2 matched 7/13 with 0.75 unmatched predictions/scan, versus V1's 6/13 with 0.625 unmatched predictions/scan. At 0.50 it matched 4/13 with 0.125 unmatched predictions/scan versus V1's 4/13 with 0.25. These threshold-specific comparisons do not establish overall superiority. Confidence scores are not necessarily calibrated across models.

**Decision:** Keep V1 as the leading low-threshold model. Higher network input resolution did not improve small-lesion detection counts at 0.10 and increased computation. No new independent test was evaluated. See [validation results](validation.json) and [run artifacts](run/).
