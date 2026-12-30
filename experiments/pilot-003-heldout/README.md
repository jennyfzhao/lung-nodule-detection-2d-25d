# Pilot 003 — held-out evaluation

- Date: 2026-12-30; local slice-validation run `runs/detect/pilot_test`.
- Checkpoint: pilot-002 `best.pt`; its local SHA-256 fingerprint is in [pilot-002 provenance](../pilot-002-baseline/provenance.json).
- Test: LIDC-IDRI-0004, 241 slices, five reference slice boxes; the original test patient was never used for fitting or validation.
- Slice command: `yolo detect val model=runs/detect/runs/nodule_detector-2/weights/best.pt data=data/yolo/data.yaml split=test device=mps batch=4 imgsz=640 name=pilot_test`.
- Grouped-lesion command: `python evaluate.py --manifest data/test.csv --weights runs/detect/runs/nodule_detector-2/weights/best.pt --device mps`.
- [Slice metrics](slice_metrics.csv) and [lesion metrics](lesion_metrics.json) were transcribed from the terminal output (slice metrics rounded as displayed). SVG plots were copied from the actual evaluation.
- Outcome: slice mAP50 = 0.00191; the simplified grouping baseline missed the only reference lesion. The test confusion matrix has 1 true positive, 622 unmatched predictions and 4 false negatives at its own evaluation settings.
- This patient is now an exploratory pilot case and must not be used as a fresh independent test in future model selection. The grouping metric is a center-distance heuristic, not the official LUNA16 benchmark.
