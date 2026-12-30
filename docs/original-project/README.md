# Original project: NoduleX (2026)

**Zhao, Jenny; Zhang, Cynthia; Condoor, Trishna.** *NoduleX: Integrated AI Tool for Detecting and Classifying Lung Nodules.* CSCI3397 team project report, 2026.

[Read the original four-page report (PDF)](NoduleX_Report.pdf)

This course project was the inspiration for the independent follow-up in this repository. NoduleX integrated YOLOv8-based candidate detection from chest CT, cross-slice post-processing, a reviewer interface, and a scan-aware educational chat prototype. The original report documents the team's design, contributions and preliminary experiments. The full report is reproduced unchanged with permission confirmed by Jenny Zhao; the original review-copy label and author credits are preserved.

## What the team reported

The course project trained an early detector on a cleaned subset of ten patients. The final reported three-epoch experiment had the following slice-level results:

| Metric | Original team report |
|---|---:|
| Precision | 0.63246 |
| Recall | 0.14166 |
| mAP@50 | 0.17224 |
| mAP@50–95 | 0.07896 |

These are historical results from the team's report (Section D.1), not results newly reproduced by this repository. The original data partition, checkpoint, raw training logs and evaluation settings were not all available for a controlled reproduction; direct numerical comparisons with the current experiment are not warranted.

The report credits Jenny and Trishna for the introduction; Jenny, Trishna and Cynthia for related work and methods; Jenny and Cynthia for experiments; and Trishna and Cynthia for conclusions. The independent project below does not replace the original collaborative attribution.

## How the independent follow-up differs

| Original NoduleX | Independent follow-up |
|---|---|
| Integrated detection, rule-based analysis and educational interface | Focuses on reproducible candidate detection and lesion-level evaluation |
| Small preliminary training study | Expanded, audited 49-patient cohort with patient-level split |
| Texture-class predictions and rule-based risk labels | One detection class; no malignancy inference or risk labels |
| Single axial slice per input | Controlled comparison of 2D, training-only resampling and 2.5D adjacent slices |
| Limited detection benchmark | Recorded validation results, frozen model selection and independent test |
| Prototype reviewer/patient interface | Local research review tools and synthetic phantom demo |

The follow-up uses newly implemented code, not the original team's application or checkpoint. Neither project is a validated clinical product.

[Research journey and full experimental results](../research-journey.md) · [Final independent evaluation](../../experiments/final-holdout/)
