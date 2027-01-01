# Lung Nodule Detection with 2D and 2.5D CT Context

**Jenny Zhao · Independent bioinformatics and biomedical ML research project**

A reproducible, research-only pipeline for detecting lung nodule candidates in chest CT and evaluating them as grouped lesions across adjacent slices. This project is an independent reimplementation and extension of the 2026 NoduleX team project by Jenny Zhao, Cynthia Zhang, and Trishna Condoor; the original team's code, model weights and CT images are not redistributed. The [original coauthored NoduleX report](docs/original-project/NoduleX_Report.pdf) is included with permission as historical context; the current results are from independent follow-up work.

**Python · PyTorch / Ultralytics YOLOv8n · DICOM / LIDC XML · NumPy · patient-level validation · Streamlit · FastAPI**

[Original team report](docs/original-project/NoduleX_Report.pdf) · [Full research journey](docs/research-journey.md) · [Final test](experiments/final-holdout/) · [Reproduce the workflow](docs/reproducibility.md)

## Try the project

**[Open the public Streamlit dashboard](https://jennyfzhao-lung-nodule-detection.streamlit.app/)** — no installation or account needed. Explore real, archived CT candidate images, overlay options, grouped detector results and the validation/independent-test comparison.

**[Watch the 52-second Streamlit + FastAPI live-inference walkthrough (MP4)](docs/demo/fastapi-live-demo.mp4)** — actual application screen captures of both frozen V1 and V2.4 models running against an approved validation scan. The inference service runs locally, not on the public site.

| Experience | What you can do | Access |
|---|---|---|
| Public Streamlit dashboard | Explore archived detections, annotations, research methods and cohort metrics; watch the live-inference walkthrough | [Open online](https://jennyfzhao-lung-nodule-detection.streamlit.app/) |
| Local Streamlit + FastAPI | Select an approved validation scan, run V1 or V2.4 inference, inspect CT previews and lesion matching | [Local setup and API contract](docs/fastapi-demo.md); private checkpoints and authorized research data required |
| Separate local CT upload | Analyze an authorized public de-identified LIDC-IDRI scan with optional matching XML references | [Local upload instructions](docs/public-deployment.md#local-live-ct-upload); private checkpoints required |

**The current public deployment is replay-only.** No hosted model inference or public CT uploads are enabled. The checkpoint weights, API token, and raw DICOM/XML files are not distributed.

### Actual live inference — V1 and V2.4

| Original V1 | Expanded-cohort V2.4 |
|---|---|
| ![V1 live inference controls and candidate count](docs/demo/fastapi-v1-overview.jpg) | ![V2.4 live inference controls and candidate count](docs/demo/fastapi-v24-overview.jpg) |
| ![V1 candidate table and exploratory reference matching](docs/demo/fastapi-v1-matching.jpg) | ![V2.4 candidate table and exploratory reference matching](docs/demo/fastapi-v24-matching.jpg) |

Both frozen models generated three grouped candidates and matched all three references in the **same single illustrative validation study** (109 axial slices; threshold 0.10; zero unmatched predictions). This is a functional integration demonstration, not an independent test or a representative performance estimate. V2.4 reused a genuine recent inference result during capture.

[Full CT overlay screenshots and data attribution](docs/demo/) · [Historical 34-second viewer walkthrough](docs/demo/research-viewer-demo.mp4)

## Research question

Can adjacent-slice anatomical context improve lung nodule detection compared with a single-slice detector, while controlling false detections per scan? To distinguish slice detection from downstream candidate utility, the project evaluates both slice-level average precision and grouped-lesion sensitivity.

## Latest result — V2.4 paired independent test

**Expanding training from 33 to 91 patients improved observed lesion sensitivity on the same 25 new test patients from 54.93% (V1) to 59.15% (V2.4).** Both checkpoints and threshold 0.10 were frozen before the new test.

| Independent test (25 patients, 71 references) | V1 | V2.4 |
|---|---:|---:|
| Matched / missed | 39 / 32 | 42 / 29 |
| Sensitivity | 54.93% | 59.15% |
| Precision | 50.65% | 53.16% |
| Unmatched predictions per scan | 1.52 | 1.48 |

Small-reference detection improved (3/9 to 6/9 below 6 mm), while ≥10 mm detection declined (17/29 to 14/29). These are descriptive, exploratory results, not proven statistical improvement or clinical validation. See the [V2 research and independent test record](experiments/v2-004-cohort-expansion/).

| Follow-up experiment | Result |
|---|---|
| [V2.1: 50 epochs](experiments/v2-001-extended-training/) | 8/13 original validation references |
| [V2.2: 1024 px](experiments/v2-002-higher-resolution/) | 9/13 original validation references |
| [V2.3: YOLOv8s](experiments/v2-003-yolov8s/) | 9/13 original validation references |
| [V2.4: 91 train patients](experiments/v2-004-cohort-expansion/) | 33/48 fresh validation references vs V1 28/48; then paired independent test above |

## Historical V1 results at a glance

The original V1 2.5D checkpoint and confidence threshold (0.10) were selected using validation data before evaluating the eight independent test patients. On held-out test, the detector matched **8 of 15 grouped reference lesions (53.3% sensitivity)** with **1.25 unmatched predictions per scan**.

| Grouped-lesion metric | Validation (8 patients) | Independent test (8 patients) |
|---|---:|---:|
| Reference lesions | 13 | 15 |
| Matched / missed references | 10 / 3 | 8 / 7 |
| Unmatched predictions | 10 | 10 |
| Sensitivity | 76.92% | 53.33% |
| Precision | 50.00% | 44.44% |
| Unmatched predictions per scan | 1.25 | 1.25 |

![Validation versus independent test performance](experiments/final-holdout/validation_test_comparison.svg)

The 23.59-percentage-point sensitivity decrease highlights the limits of generalization on this small cohort. The model misses nearly half of the independent test references and is **not a clinical tool**. See the [final evaluation and limitations](experiments/final-holdout/) and [frozen model selection](experiments/final-selection.json).

## Research journey: decisions and results

| Stage | What I did | What I learned / obtained |
|---|---|---|
| [1. Original NoduleX](docs/original-project/) | Co-developed the initial CT detection and review concept | Preliminary detector with limited recall motivated a focused follow-up |
| [2. Pilot](experiments/pilot-002-baseline/) | Trained a 20-epoch model on nine eligible patients | Validation mAP@50 of 0.85606; [pilot test mAP@50](experiments/pilot-003-heldout/) of 0.00191 exposed weak generalization |
| [3. Cohort expansion and QC](docs/expanded-cohort.md) | Audited 50 new cases, retained 40 and combined with nine pilot cases | 49 patients, 11,630 verified image-label pairs, frozen 33/8/8 split |
| [4. All-slice baseline](experiments/expansion-003-baseline/) | Trained YOLOv8n with all 8,000 training images | Validation mAP@50 0.23940; 8/13 grouped references matched at threshold 0.10 |
| [5. Positive resampling](experiments/expansion-004-sampling/) | Increased positive sampling to 25% while controlling training budget | 9/13 matched but 29 unmatched predictions versus nine for baseline; weaker trade-off |
| [6. 2.5D context](experiments/expansion-006-context/) | Encoded neighboring slices, verified pairs and trained same architecture | 10/13 grouped references matched; validation sensitivity 76.92%, mAP@50 0.26846 |
| [7. Validation error audit and model freeze](experiments/final-selection.json) | Examined size-stratified counts, generated local review gallery, selected 2.5D at 0.10 | Frozen checkpoint and threshold fingerprints before independent test |
| [8. Independent test](experiments/final-holdout/) | Evaluated selected method once on eight new test patients | 8/15 matched references; 53.33% sensitivity, revealing a generalization gap |

For the question, method, measured outcome, decision, and source evidence at every stage, see the [complete research journey](docs/research-journey.md).

## Dataset and workflow

The LIDC-IDRI dataset supplies chest CT series and multiple reader contours. An initial nine-patient pilot exposed weak performance on a one-patient test partition, motivating a larger experiment. Fifty new studies were downloaded and audited; 40 met the conservative inclusion criteria. Previously examined pilot patients were assigned only to training.

| Frozen partition | Patients | Axial slices |
|---|---:|---:|
| Training | 33 | 8,000 |
| Validation | 8 | 1,947 |
| Independent test | 8 | 1,683 |
| **Total** | **49** | **11,630** |

```mermaid
flowchart TD
  A[Public LIDC-IDRI CT and reader contours] --> B[Series identity and geometry QC]
  B --> C[Patient-level frozen split]
  C --> D[HU windowing and consensus annotation boxes]
  D --> E[2D baseline]
  D --> F[2D positive resampling]
  D --> G[2.5D neighboring-slice channels]
  E --> H[Validation slice metrics and grouped lesion trade-off]
  F --> H
  G --> H
  H --> I[Freeze 2.5D checkpoint and threshold]
  I --> J[Independent test once]
  D --> K[Local-only validation error review]
```

![Schematic comparison of repeated central-slice and adjacent-slice channels](docs/figures/context-input.svg)

2.5D uses the previous, central and following axial slices as three image channels; YOLOv8n remains a 2D detector, not a fully 3D network. Candidates are linked using physical spacing and group centers are matched one-to-one within 5 mm. See [cohort QC](docs/expanded-cohort.md) and [experiment design](experiments/README.md).

## Controlled validation experiments

All three expanded experiments used 33 training, eight validation and eight independent test patients, 20 training epochs and 640-pixel input. The test partition was not used for model selection.

| Model | Slice mAP@50 | Slice mAP@50–95 | Grouped lesions matched at 0.10 | FP/scan at 0.10 |
|---|---:|---:|---:|---:|
| 2D all slices | 0.23940 | **0.12936** | 8/13 | 1.125 |
| 2D positive-slice resampling | 0.18712 | 0.09479 | 9/13 | 3.625 |
| 2.5D adjacent-slice context | **0.26846** | 0.12676 | **10/13** | 1.250 |

![Paired 2D and 2.5D grouped lesion sensitivity trade-off](experiments/expansion-006-context/lesion_tradeoff.svg)

Positive resampling recovered one additional reference at confidence 0.10, but substantially increased false positives and reduced slice AP. In contrast, 2.5D improved grouped-lesion sensitivity by 15.38 percentage points against the 2D baseline at the same numerical confidence threshold with one additional unmatched prediction across eight scans. Stricter slice mAP decreased slightly. Confidence scores need not be calibrated across runs, and the 2.5D configuration disabled hue/saturation augmentation to preserve anatomical channel meaning; this is a deliberate difference beyond input construction. The comparison is exploratory rather than statistically conclusive.

## Error analysis

Only 471/8,000 training slices contained consensus reference boxes (5.89%). At confidence 0.10, the validation size strata showed the following net gains:

| Approximate reference box diameter | 2D matched | 2.5D matched |
|---|---:|---:|
| <6 mm | 0/2 | 1/2 |
| 6–<10 mm | 4/5 | 5/5 |
| ≥10 mm | 4/6 | 4/6 |

The small sample and approximate in-plane box measurements limit interpretation. The validation-only error review script generates local contact sheets for missed references and unmatched predictions, preserving nearby axial context without exporting medical images to the repository. Manual anatomical categories were not completed or adjudicated in the archived results. See [size audit and error-analysis protocol](experiments/expansion-006-context/) for the full comparison.

## Repository guide

| Path | Purpose |
|---|---|
| [nodules/](nodules/) | CT ingestion, annotation processing, candidate grouping and evaluation |
| [experiments/](experiments/) | Original aggregate run metrics, configurations, plots, frozen cohorts and final holdout result |
| [docs/](docs/) | Research journey, historical team report, reproducibility, quality control and future work |
| [tests/](tests/) | Synthetic geometry, matching, split guards and archive integrity tests |
| [public_app.py](public_app.py) · [live_app.py](live_app.py) | Public archived-output dashboard and private local CT upload/inference app |
| [inference_api.py](inference_api.py) · [nodules/api_panel.py](nodules/api_panel.py) | Authenticated, bounded research inference API and Streamlit client |
| [app.py](app.py) · [research_app.py](research_app.py) | Synthetic demo and local validation-only trained-detector viewer |
| [final_holdout.py](final_holdout.py) | Checkpoint and threshold freeze, then guarded test inference |

## Reproduce the software

Python 3.11 is recommended. Check the recorded [environment](experiments/environment/) for the original ML dependencies.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python evaluate.py
streamlit run app.py --server.address 127.0.0.1
```

The quick start does not require downloaded CT data or a trained model. The Streamlit demo uses a synthetic phantom and scripted detections; its metrics test software behavior, not trained-model performance.

**Try the trained detector locally:** If you have the prepared public validation CT data and original frozen checkpoint, run `python -m streamlit run research_app.py --server.address 127.0.0.1` in the ML environment. This interactive research-only viewer runs the actual 2.5D detector, displays grouped candidates on axial slices, and optionally overlays reader-consensus references. It does not accept personal scans or expose the independent test. See the [local viewer guide](docs/local-viewer.md).

For the actual real-data experiment, obtain authorized de-identified data from [TCIA LIDC-IDRI](https://www.cancerimagingarchive.net/collection/lidc-idri/) and follow the [full reproduction guide](docs/reproducibility.md). The frozen split and cohort QC files use public dataset identifiers from IDC. Generated manifests with local paths, raw scans and annotations, model weights, private review records and full candidate image exports remain local. The only CT visuals published here are limited, attributed viewer screenshots and a screenshot-based walkthrough. Check the applicable dataset and upstream software/weight usage terms before redistribution. The final test result has already been recorded; do not use it for iterative tuning.

## Limitations and next research directions

- This is a small, selected subset from one public dataset, not an external validation cohort or a representative screening population.
- Reader-consensus reference groups and heuristic cross-slice linking may split or merge findings. Group centers within 5 mm are considered matched; this is not the official LUNA16 evaluation protocol. Approximate bounding-box measurements are not segmented volumes.
- The test results are exploratory and lack patient-clustered confidence intervals; no test slice mAP or baseline test comparison was performed in the final evaluation.
- The final detector is a single-class candidate generator, not a malignancy classifier or patient-level diagnostic model.
- Future research could examine annotation uncertainty, larger inputs, candidate-level false-positive reduction and diverse independent cohorts. Any refinement requires a new untouched test cohort rather than optimization on the recorded final test.

See [experiment history](experiments/README.md), [pilot limitations](docs/pilot-results.md), and [future research roadmap](docs/roadmap.md).

## References

- Zhao J., Zhang C., Condoor T. (2026). *NoduleX: Integrated AI Tool for Detecting and Classifying Lung Nodules.* CSCI3397 team project report. [Report and historical context](docs/original-project/).

- Armato SG III et al. (2011). The Lung Image Database Consortium (LIDC) and Image Database Resource Initiative (IDRI): a completed reference database of lung nodules on CT scans. *Medical Physics*, 38(2), 915–931. DOI: 10.1118/1.3528204.
- Armato III et al. (2015). Data From LIDC-IDRI [Data set]. The Cancer Imaging Archive. DOI: 10.7937/K9/TCIA.2015.LO9QL9SX.
- [LIDC-IDRI collection (TCIA)](https://www.cancerimagingarchive.net/collection/lidc-idri/)
- [Ultralytics YOLO documentation](https://docs.ultralytics.com/)
- [LUNA16 evaluation context](https://luna16.grand-challenge.org/)
