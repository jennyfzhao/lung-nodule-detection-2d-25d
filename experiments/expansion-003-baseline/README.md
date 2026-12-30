# Expansion 003 — 20-epoch all-slice baseline

- Date: 2026-12-30; actual run `runs/detect/runs/expanded_baseline`.
- Question: Can a detector learn on the larger, more diverse annotated cohort? The earlier pilot had a different validation set, so the two validation AP values are not a controlled head-to-head comparison.
- Data: frozen 49-patient cohort (33 train / 8 validation / 8 test). Verified 8,000/1,947/1,683 matching image-label pairs. Training includes 471 positive slices (5.8875%); validation contains 104 reference boxes across 103 slices.
- Command: `python train.py data/yolo_expanded/data.yaml --device mps --epochs 20 --batch 4 --name expanded_baseline`.
- Initialization: fresh YOLOv8n pretrained weights, 640 px, seed 42, Apple M5 Pro MPS, Ultralytics 8.4.267, torch 2.16.0, Python 3.11.18.
- Runtime: 2,181.95 seconds (36.37 minutes).
- Peak validation mAP50 = 0.24434 (epoch 18); peak validation mAP50–95 = 0.12936 (epoch 19, selected checkpoint). At epoch 19, precision = 0.33451, recall = 0.24167, mAP50 = 0.23940. Final checkpoint revalidation in the terminal displayed approximately 0.333 precision, 0.240 recall, 0.239 mAP50, 0.129 mAP50–95. Small rounding/revalidation differences are possible, including nondeterministic MPS operations.
- Final epoch: precision 0.38321, recall 0.26923, mAP50 0.23542, mAP50–95 0.12613.
- Validation AP rose late in training, unlike the small pilot. The selected model has modest recall; the confusion matrix also indicates many unmatched predictions at its own thresholds. Improvement hypotheses include imbalance, small-object localization, data diversity and training schedule.
- **Independent test not evaluated.** Model selection and any threshold tuning use validation only.

See [original results](results.csv), [curves](results.svg), [configuration](args.yaml), [checkpoint hashes](provenance.json), and the [frozen split](../cohorts/expanded_split.json). Raw images and weights are kept locally.
