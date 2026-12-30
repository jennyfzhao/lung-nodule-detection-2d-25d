# Pilot 002 — 20-epoch baseline

- Date: 2026-12-30; local run `runs/detect/runs/nodule_detector-2`.
- Question: Can YOLOv8n learn the initial consensus bounding boxes on seven training patients?
- Command: `python train.py data/yolo/data.yaml --device mps --epochs 20 --batch 4`.
- Fresh pretrained initialization, same patient split as pilot 001. No tuning on test data.
- Runtime: 311.645 seconds; best validation mAP50 and mAP50–95 at epoch 13 (0.85606, 0.49357).
- Final epoch mAP50 = 0.48690; validation performance declined after the peak. This warrants investigation, not a conclusion of generalizable accuracy.
- [Original per-epoch CSV](results.csv), [original metric curves](results.svg), [sanitized training settings](args.yaml), [checkpoint hashes](provenance.json).

Training used the original source snapshot; exact MPS reproduction is not guaranteed because some operations were nondeterministic.
