# V2.3: higher model capacity (completed)

Compare pretrained YOLOv8s (small) with V1's pretrained YOLOv8n (nano). Keep the same 2.5D channels, 640-pixel network resolution, 20-epoch budget, batch four, MPS device, seed 42, patient-level train/validation split and 15-epoch patience. The alternative architecture has its own pretrained initialization, and the automatic optimizer may choose different settings; this is a comparison of model configurations rather than an isolated parameter-count intervention.

```bash
python train.py data/yolo_expanded_25d/data.yaml --weights yolov8s.pt --device mps --epochs 20 --batch 4 --imgsz 640 --name expanded_25d_v23 --input-mode 2.5d
python evaluate.py --manifest data/expanded_cohort/val.csv --validation-split experiments/cohorts/expanded_split.json --weights runs/detect/runs/expanded_25d_v23/weights/best.pt --device mps --input-mode 2.5d --imgsz 640 | tee data/expanded_25d_v23_val_lesions.json
python archive_run.py runs/detect/runs/expanded_25d_v23 experiments/v2-003-yolov8s/run
cp data/expanded_25d_v23_val_lesions.json experiments/v2-003-yolov8s/validation.json
```

Compare matched lesions and unmatched predictions per scan at threshold 0.10, other sampled thresholds, approximate size strata, and slice AP. Retain the existing deployed V1 model until validation provides evidence for an alternative. Do not evaluate the old independent-test cohort again; reserve a new untouched patient cohort for final evaluation. ## Results

Completed 20 epochs in 73.5 minutes. Peak slice mAP@50–95 was 0.08944 at epoch 20 (mAP@50 0.17374). At threshold 0.10, 9/13 references were matched (69.23% sensitivity), with 14 unmatched predictions (1.75 per scan) and 39.13% precision. V1 matched 10/13 with 1.25 unmatched predictions per scan. At 0.25, V2.3 matched eight references with 0.875 unmatched predictions per scan versus V1's six and 0.625. The numerical confidence thresholds are not necessarily comparable in calibration across models. No new independent test was evaluated.

**Decision:** Retain V1 at its original operating point and investigate cohort diversity rather than further increasing capacity. See [validation results](validation.json) and [archived run](run/).
