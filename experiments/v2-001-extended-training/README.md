# V2.1: extended 2.5D training

**Question:** Does extending the original 640-pixel YOLOv8n training budget from 20 to 50 epochs improve grouped-lesion validation sensitivity? Both experiments use the same 33 training and eight validation patients, pretrained YOLOv8n initialization, seed 42, batch size four and early-stopping patience 15. The epoch-dependent learning-rate and augmentation schedules necessarily differ. No independent test inference was performed for V2.1.

All 50 epochs completed (~95 minutes). The highest validation slice mAP@50–95 occurred at epoch 38 (0.11724; mAP@50 0.25615 there). At the previously frozen numerical threshold of 0.10, the V2.1 checkpoint matched eight of 13 validation references with 11 unmatched predictions (1.375 per scan), versus 10 matched and 10 unmatched for V1.

| Validation metric (threshold 0.10 for grouped lesions) | V1 | V2.1 |
|---|---:|---:|
| Matched references | 10/13 | 8/13 |
| Sensitivity | 76.92% | 61.54% |
| Precision | 50.00% | 42.11% |
| Unmatched predictions per scan | 1.25 | 1.375 |
| Peak slice mAP@50–95 | 0.12676 | 0.11724 |

**Decision:** Retain V1 as the current research checkpoint. Longer training did not improve the primary low-threshold operating point. This small cohort does not establish why or demonstrate performance on unseen test patients. V2.2 will isolate input resolution against V1's 20-epoch budget.

See [validation operating points](validation.json) and [archived training metrics and configuration](run/). Weights remain private.
