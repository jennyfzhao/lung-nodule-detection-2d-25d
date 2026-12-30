# Pilot 001 — one-epoch smoke test

- Date: 2026-12-30; local run `runs/detect/runs/nodule_detector`.
- Question: Can the real CT pipeline load, train, validate, and write checkpoints?
- Command: `python train.py data/yolo/data.yaml --device mps --epochs 1 --batch 4`.
- Cohort: [frozen patient split](../cohorts/pilot_split.json).
- Runtime: 19.489 seconds (recorded CSV). Validation precision, recall and both AP metrics were zero.
- Outcome: engineering smoke test completed, no claim of useful detection accuracy.
- Reproduce from the initial repository snapshot (commit `3f6f6ae67c74a3d29bbbec658a9f043e34281109`) or the current workflow using that frozen split.
