# Improvement roadmap

## 1. Make data and labels trustworthy
- Verify series/annotation identity, pixel dimensions and physical orientation using real LIDC overlays.
- Audit reader consensus, inclusion/exclusion and ambiguous lesions; compare >=2 readers versus higher consensus.
- Preserve normal and hard-negative slices. Report patient counts, nodules, texture and size distributions per partition.
- Save an immutable pseudonymous split manifest and hashes, not scans or identifiers.

## 2. Establish stronger detection results
- Single-class YOLO baseline first; then compare 2.5D multi-slice input, larger image sizes and a 3D candidate detector.
- Tune sampling, loss and augmentation on validation data; report inference time and GPU memory.
- Compare precision/recall and mAP with lesion-level FROC; stratify false negatives by size and appearance and false positives by vessels, pleura and artifacts.
- Match lesions using independently curated annotations and follow an established challenge protocol if benchmarking against published systems.

## 3. Upgrade analysis
- Replace bounding-box volume approximations with segmentation and physical voxel volume.
- Train a candidate-level false-positive reduction model using 3D patches and compare against radiomics/logistic regression.
- If assessing malignancy, specify outcome labels and their provenance. Radiologist malignancy ratings are subjective suspicion, not pathology-confirmed cancer. Keep these separate.
- Test discrimination and calibration, patient-level bootstrap intervals, and independent cohort validation before any clinical interpretation.

## 4. Review experience and engineering
- Add de-identified local DICOM viewer with clear orientation/spacing and review audit log.
- Compare accepted-only summaries to reference facts; test unsupported questions and ensure the assistant abstains.
- Add DICOM/annotation integration tests on synthetic fixtures, CI, package version lock, and documented reproducible experiments.
- Consider Docker and a GPU training configuration after validating the data pipeline. Never upload medical data or model secrets.

## Portfolio priority
The initial milestone is complete: frozen cohort QC, comparative model development, validation-only threshold selection and the independent test. The final result documents a substantial generalization gap. Future experiments should prioritize improved reference and error adjudication, candidate detection, and a new independent cohort rather than tuning against the recorded test or expanding the UI before detector validity is established.
