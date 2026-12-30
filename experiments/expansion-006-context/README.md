# Expansion 006 — adjacent-slice 2.5D input

Status: implementation and synthetic unit tests complete; real dataset preparation, training and validation pending.

**Hypothesis:** Adjacent-slice context can help distinguish a nodule from structures that look similar in one slice, improving sensitivity at comparable false-positive burden. This is 2.5D input to a 2D YOLOv8n, not a 3D CNN.

For center slice z, encode windowed HU values from z-1, z and z+1 in R, G and B respectively. Repeat the closest available slice at volume boundaries. No cross-patient context; preserve native spacing (neighbor distances vary by scan), original central-slice boxes, all 8,000 training samples and the frozen 33/8/8 patient split. The same deterministic split, model initialization, 20 epochs, image size 640, batch 4 and seed 42 are retained. Hue/saturation augmentation and channel reversal are disabled for the 2.5D run because channels have anatomical meaning; this is a deliberate augmentation difference from the 2D baseline. Brightness augmentation remains enabled. Inference converts RGB to BGR for the Ultralytics ndarray API, so the network receives the same channel order used in training.

```bash
python prepare.py data/expanded_cohort/manifest.csv data/yolo_expanded_25d \
  --split-file experiments/cohorts/expanded_split.json --input-mode 2.5d

python verify_context.py data/yolo_expanded data/yolo_expanded_25d

python train.py data/yolo_expanded_25d/data.yaml --device mps --epochs 20 \
  --batch 4 --name expanded_25d --input-mode 2.5d

python evaluate.py --manifest data/expanded_cohort/val.csv \
  --weights runs/detect/runs/expanded_25d/weights/best.pt --device mps \
  --input-mode 2.5d | tee data/expanded_25d_val_lesions.json
```

Verification must match filenames, split membership, image-label pairs, exact labels and the channel content of every transformed training and validation image against the original axial PNGs. Test labels/filenames remain unchanged; no test inference is run. Expected 8,000/1,947/1,683 images by partition. Compare selected validation checkpoint AP and the observed lesion sensitivity–FP/scan points against expansion-003/005. At 0.10 the baseline found 8/13 reference lesions with 1.125 FP/scan. As no threshold is finalized, compare the full set of four sampled operating points. Do not unlock the independent test until model/threshold selection is finalized. If context fails to improve results, document that outcome and investigate annotation errors, small-lesion performance or additional training diversity.

Unit tests check RGB channels, boundary repetition and BGR inference encoding. Real training still must be run on the local machine.
