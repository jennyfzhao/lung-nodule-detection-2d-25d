# Initial real-data pilot

## Scope

Research software validation, not clinical validation. Nine LIDC-IDRI patients were included after review of ten downloaded CT series; LIDC-IDRI-0009 was held out from this pilot because its reader annotations did not yield boxes under the current consensus rule (not evidence of absence of nodules). Each series was matched to a unique XML file and all 458 reader ROIs across the original ten scans matched their SOP instance and recorded axial position. The nine included scans yielded 102 consensus slice boxes on 98 positive slices.

| Partition | Patients | Slices | Positive slices |
|---|---:|---:|---:|
| Training | 7 | 1,222 | 84 |
| Validation | 1 | 133 | 9 |
| Test | 1 | 241 | 5 |

Patient-level split (seed 42): train 0002, 0003, 0005, 0006, 0007, 0008, 0010; validation 0001; test 0004 (public LIDC-IDRI study identifiers).

## Baseline

YOLOv8n (pretrained initialization), image size 640, batch 4, 20 epochs, seed 42, Apple M5 Pro MPS, Python 3.11.18, torch 2.16.0, Ultralytics 8.4.267. Runtime 311.645 s. MPS emitted a nondeterministic-operation warning; seeded training does not guarantee exact reproducibility.

| Slice-level metric | Validation, epoch 13 | Validation, epoch 20 | Test, best checkpoint |
|---|---:|---:|---:|
| Precision | 0.69211 | 0.54164 | 0.00161 |
| Recall | 0.77778 | 0.66667 | 0.2 |
| mAP@0.50 | 0.85606 | 0.48690 | 0.00191 |
| mAP@0.50:0.95 | 0.49357 | 0.35879 | 0.000316 |

The best validation value for both AP metrics occurred at epoch 13. Validation had only nine annotated slice-level targets; test had only five. Test confusion matrix showed one matched box, four missed boxes, and 622 unmatched predictions at the matrix's evaluation settings. The very large drop on the previously unseen patient means the high validation score should not be interpreted as evidence of generalization. Possible contributors include the small cohort, highly imbalanced slices, domain variability, and unstable validation estimates.

The local geometric grouping/evaluation baseline (5 mm center-distance matching, one test scan, not official LUNA16 scoring) reported zero true-positive lesions and one missed lesion at every reported threshold. At confidence 0.1 and 0.25 there was one unmatched candidate; at 0.5 and 0.75 no candidates remained. Precision is undefined with zero predictions. This is separate from slice-level metrics.

## Next experiment

Expand the cohort using a reproducible sampling procedure with matching annotations, audit labels and CT geometry, and freeze a fresh patient-level split with a larger validation cohort and new independent test patients. Treat the existing pilot test as exploratory from this point onward. Compare a baseline trained on all slices against a training-only hard-negative/positive sampling intervention on identical validation patients, rather than tuning against pilot test performance. Document data coverage, lesion size/appearance, and acquisition variation. Use the independent test once after model selection.

Data: Armato III et al., Data From LIDC-IDRI (2015), The Cancer Imaging Archive, https://doi.org/10.7937/K9/TCIA.2015.LO9QL9SX.
