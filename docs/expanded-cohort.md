# Expanded cohort audit and frozen split (2026-12-30)

## Acquisition and QC

The seeded random selection of 50 additional public LIDC-IDRI studies was downloaded successfully. All 50 CT series matched exactly one XML file. The decoded series contained 12,036 slices and 2,430 reader ROI contours; 10 of those ROIs in one series failed the SOP-instance/z-position check (LIDC-IDRI-0017). The parser yielded 569 consensus slice boxes before exclusion.

| Audit status | New patients | Decision |
|---|---:|---|
| Pass, consensus boxes | 39 | Include |
| Pass, no nodule marks | 1 | Include as operational reference-negative, not disease-free |
| Reader marks but no consensus boxes | 9 | Review before any future use; not presumed negative |
| ROI SOP/z mismatch | 1 | Exclude pending review |
| Total | 50 | 40 eligible |

The quality-control rules are applied before any expanded training. This conservative selection excludes uncertain annotations and can enrich the cohort for visible consensus nodules; it limits generalization and population-representativeness claims. Slice-level background images within included series remain in the dataset.

The 10 review cases are recorded in the [full expansion audit](../experiments/cohorts/expansion_qc.csv); no patient scans are committed. This audit checks identity, axial geometry and reference alignment programmatically; it is not a manual clinical validation. Visual checks should be done on training/validation annotations, without inspecting new test model predictions.

## Reproducible partition

Combine the 40 eligible expansion cases with the nine eligible original pilot cases. Put all previously examined pilot cases in training only (pilot 0009 remains excluded). Shuffle newly eligible patient IDs with Python random seed 42; allocate 20% to test, 20% to validation, remainder to training. Freeze membership before image preparation.

| Split | Patients | Expected slices | Positive slices | Consensus slice boxes |
|---|---:|---:|---:|---:|
| Train | 33 | 8,000 | 471 | 495 |
| Validation | 8 | 1,947 | 103 | 104 |
| Test | 8 | 1,683 | 66 | 67 |
| Total | 49 | 11,630 | 640 | 666 |

All 8 validation and all 8 test patients are new to the model; no previously seen pilot cases are in either held-out split. The operational reference-negative patient may occur in any partition. The split and counts were computed from actual DICOM/annotation QC, not from trained-model outputs. Dataset preparation was subsequently verified: all 11,630 images had corresponding labels and counts matched this audit. The all-slice baseline is documented in [expansion-003](../experiments/expansion-003-baseline/).

See [frozen split](../experiments/cohorts/expanded_split.json), [included series](../experiments/cohorts/expanded_included.csv), and [reproducible procedure](reproducibility.md).
