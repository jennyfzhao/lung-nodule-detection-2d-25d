# Research journey: from NoduleX to independent CT detection evaluation

This record follows the actual sequence of work, including negative results and why they motivated the next stage. Each stage links to its original evidence. The original coauthored report is preserved [here](original-project/NoduleX_Report.pdf); all subsequent stages are independent follow-up work.

## Stage 1 — Establish a reproducible research question

**Motivation.** The team project integrated CT detection, grouping and review, but its detector had limited recall and only a small initial experiment. Rather than attempting to reproduce the unavailable original weights or build a malignancy classifier, the follow-up asks whether adjacent-slice context improves detection of grouped nodule candidates and how well the selected method generalizes to an independent cohort.

**What was implemented.** Python modules for DICOM ingestion, Hounsfield-unit conversion, consensus annotation parsing, YOLO label export, patient-level splits, physical-space candidate linking, and greedy one-to-one lesion matching. A generated phantom with two scripted target lesions and one unmatched prediction checks the metric accounting and local review interface.

**Output.** Repeatable software checks using synthetic data; the demo is not a trained-model benchmark. See [original project background](original-project/), [core implementation](../nodules/), [tests](../tests/) and [reproduction guide](reproducibility.md).

## Stage 2 — Pilot the detector and discover a generalization problem

**Question.** Can YOLOv8n learn the initial consensus slice annotations?

- A one-epoch smoke test exercised the complete data-to-training pipeline: validation mAP@50 = 0.
- The nine eligible patients were split 7 training / 1 validation / 1 test. The 20-epoch pilot peaked at validation mAP@50 = **0.85606** and mAP@50–95 = **0.49357** (epoch 13).
- The one previously held-out test patient gave slice mAP@50 = **0.00191**; the grouped evaluator missed the only reference lesion.

![Pilot training results](../experiments/pilot-002-baseline/results.svg)

**Decision.** The high validation score on one patient was not evidence of generalization. Expand the cohort and make both held-out partitions larger. Previously examined pilot cases were allocated only to expanded training, never reused as new held-out evaluation patients.

**Evidence:** [Smoke test](../experiments/pilot-001-smoke/) · [20-epoch pilot](../experiments/pilot-002-baseline/) · [Pilot test](../experiments/pilot-003-heldout/).

## Stage 3 — Audit and freeze the expanded dataset

**Question.** Can a larger, better-audited cohort support a more credible validation and independent test?

Fifty new public LIDC-IDRI studies were selected, downloaded and matched to XML annotations. The audit checked scan identity, axial geometry, reader ROI alignment and consensus boxes.

| Outcome | New patients |
|---|---:|
| Eligible with consensus boxes | 39 |
| Eligible reference-negative (not presumed disease-free) | 1 |
| Reader marks but no consensus boxes; deferred | 9 |
| ROI/SOP or z mismatch; deferred | 1 |
| Total | 50 |

The 40 eligible additions plus nine original pilot patients yielded **49 patients**. A frozen, patient-level split retained 11,630 matching image/label pairs.

| Partition | Patients | Axial slices | Positive slices | Reference slice boxes |
|---|---:|---:|---:|---:|
| Training | 33 | 8,000 | 471 | 495 |
| Validation | 8 | 1,947 | 103 | 104 |
| Independent test | 8 | 1,683 | 66 | 67 |

Only **5.89%** of training slices contained positive annotations. This suggested potential class imbalance while preserving normal/background slices.

**Decision.** Keep the split fixed across the expanded experiments and leave test inference untouched until model selection. The conservative inclusion policy limits population representativeness.

**Evidence:** [Cohort audit and inclusion decisions](expanded-cohort.md) · [Frozen split](../experiments/cohorts/expanded_split.json).

## Stage 4 — Establish an all-slice 2D baseline

**Question.** How does the detector perform with more diverse data and every training slice retained?

YOLOv8n was trained for 20 epochs at 640 px, batch 4, seed 42, with the frozen cohort. The selected checkpoint (epoch 19, highest validation mAP@50–95) achieved:

- Slice precision: **0.33451**; recall: **0.24167**.
- mAP@50: **0.23940**; mAP@50–95: **0.12936**.
- At grouped confidence threshold 0.10: **8/13** reference lesions matched, nine unmatched predictions (1.125 per scan).

![Expanded 2D baseline training curves](../experiments/expansion-003-baseline/results.svg)

**Decision.** Test training-only resampling as a controlled change while keeping the number of samples, held-out cases and training schedule constant.

**Evidence:** [2D baseline results and settings](../experiments/expansion-003-baseline/).

## Stage 5 — Test whether positive-slice resampling helps

**Question.** Would more positive training slices improve detection?

The 8,000-sample training budget was preserved, but positive slices were increased from 471 to 2,000, with sampling of existing slices. The validation and test pairs were unchanged.

| Validation metric | All-slice 2D | Resampled 2D |
|---|---:|---:|
| mAP@50 | 0.23940 | 0.18712 |
| mAP@50–95 | 0.12936 | 0.09479 |
| Matched lesions at 0.10 | 8/13 | 9/13 |
| Unmatched predictions at 0.10 | 9 | 29 |
| Unmatched predictions per scan | 1.125 | 3.625 |

**Decision.** Resampling recovered one more reference at 0.10 but added 20 unmatched predictions and reduced slice AP. The all-slice baseline was retained as the comparator for a different hypothesis: adjacent-slice anatomy.

**Evidence:** [Resampling configuration and results](../experiments/expansion-004-sampling/) · [Paired validation at four thresholds](../experiments/expansion-005-lesion-comparison/).

## Stage 6 — Introduce 2.5D anatomical context

**Question.** Could neighboring axial slices help distinguish candidates from structures that look similar in only one slice?

![2D versus 2.5D input construction](figures/context-input.svg)

For each central slice, the three channels contain previous, central and next windowed slices instead of three copies of one slice. The detector remains a 2D CNN; central annotations and native spacing are unchanged. All 8,000 training and 1,947 validation channel encodings and labels passed verification; 1,683 test pairs were checked for names/labels only without inspecting test pixel content. Color hue/saturation augmentation was disabled to preserve channel meaning, a deliberate difference from the baseline.

| Selected validation metric | All-slice 2D | 2.5D |
|---|---:|---:|
| mAP@50 | 0.23940 | 0.26846 |
| mAP@50–95 | 0.12936 | 0.12676 |
| Slice precision | 0.33451 | 0.52050 |
| Slice recall | 0.24167 | 0.29808 |
| Matched references at 0.10 | 8/13 | 10/13 |
| Unmatched predictions per scan | 1.125 | 1.250 |

![2.5D training curves](../experiments/expansion-006-context/run/results.svg)

![Grouped lesion sensitivity versus unmatched predictions](../experiments/expansion-006-context/lesion_tradeoff.svg)

At threshold 0.10, 2.5D improved grouped validation sensitivity by 15.38 percentage points with one additional unmatched prediction across eight scans. Stricter slice AP slightly decreased. The measured improvement is exploratory, not a claim of statistically established superiority.

**Evidence:** [Context construction, verification, results, size and error audit](../experiments/expansion-006-context/).

## Stage 7 — Examine validation errors and select the method

**Question.** Where did the validation gains occur, and which operating point should be evaluated independently?

| Approximate reference diameter | Count | 2D matched | 2.5D matched |
|---|---:|---:|---:|
| <6 mm | 2 | 0 | 1 |
| 6–<10 mm | 5 | 4 | 5 |
| ≥10 mm | 6 | 4 | 4 |

The size strata indicate net gains among smaller reference boxes, with too few cases for reliable subtype conclusions. A local validation-only error gallery was generated for the three missed references and ten unmatched predictions at context threshold 0.10; anatomical error categories were not adjudicated or archived.

**Decision.** Select the 2.5D checkpoint and confidence threshold 0.10 to prioritize validation lesion sensitivity. Record checkpoint, split and validation-file fingerprints before test inference.

**Evidence:** [Size audit and paired JSON](../experiments/expansion-006-context/) · [Frozen selection](../experiments/final-selection.json) · [Guarded selection and test evaluator](../final_holdout.py).

## Stage 8 — Evaluate the frozen model on unseen patients

**Question.** How well did the selected method generalize to the eight independent test patients?

| Grouped-lesion metric | Validation | Independent test |
|---|---:|---:|
| Scans | 8 | 8 |
| Reference lesions | 13 | 15 |
| Matched references | 10 | 8 |
| Missed references | 3 | 7 |
| Unmatched predictions | 10 | 10 |
| Sensitivity | 76.92% | 53.33% |
| Precision | 50.00% | 44.44% |
| Unmatched predictions per scan | 1.25 | 1.25 |

![Final validation versus independent test](../experiments/final-holdout/validation_test_comparison.svg)

The measured sensitivity decreased by 23.59 percentage points. The final result demonstrates a generalization gap, not clinical reliability. It does not demonstrate that 2.5D beats 2D on independent test, because neither comparator was run on that test cohort. Test slice AP was not measured.

**Research conclusion.** The experimental workflow established a reproducible candidate-detection and evaluation methodology, showed why resampling was not attractive at the chosen validation operating point, and observed a promising but preliminary validation benefit from adjacent-slice context. The negative held-out finding informs future work: improve reference adjudication and localization, experiment with candidate-level false-positive reduction, and evaluate subsequent model changes with a new independent cohort.

**Evidence:** [Original independent-test JSON, comparison table and interpretation](../experiments/final-holdout/) · [Reproduction steps](reproducibility.md) · [Future research](roadmap.md).
