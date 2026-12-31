# Try the detector locally

This repository includes multiple Streamlit interfaces:

| App | Purpose | Local files required |
|---|---|---|
| `app.py` | Synthetic CT phantom and scripted candidates | None beyond Python dependencies |
| `research_app.py` | Run the frozen 2.5D checkpoint on one of the eight public de-identified LIDC-IDRI validation studies | Local validation manifest, CT/XML files, original checkpoint and frozen artifacts |
| `public_app.py` | Public interactive replay of recorded validation outputs | None beyond Python dependencies |
| `live_app.py` | Local live inference on authorized, public de-identified LIDC-IDRI DICOM ZIP files and optional matching XML | Original checkpoint, frozen artifacts, research CT files |

The real-data viewer is a research demonstration, not a clinical or consumer diagnostic tool. It does not support uploading personal scans. The independent test cohort is deliberately excluded, and model weights and scans are not distributed with this repository.

## On the machine used for training

From the repository root in the original ML environment:

```bash
conda activate lung-nodule
python -m streamlit run research_app.py --server.address 127.0.0.1
```

Choose a validation study and MPS (Apple GPU) or CPU, then click **Run 2.5D detection**. Scroll through axial slices, jump to a grouped candidate, and turn on the separate reference overlay to compare box locations. Inference may take a few minutes, depending on the scan and device. The frozen checkpoint, validation archive and split fingerprints are verified before inference.

The tool preserves the original evaluation configuration: inference confidence floor 0.05, physical-space candidate grouping, and frozen grouped-candidate threshold 0.10. It is for visual exploration, not recalibrating or tuning the final test. The displayed scores and approximate box diameters are not clinical probabilities or measurements.

If you only want to try the UI without any CT data or ML checkpoint:

```bash
python -m streamlit run app.py --server.address 127.0.0.1
```

See the [public deployment and local upload guide](public-deployment.md). The upload and validation inference apps must run locally. Keep DICOMs, XML files, full candidate image exports, and weights outside the public Git repository. See the [captioned walkthrough and limited, attributed screenshots](demo/) for an example of actual validation model output. Refer to the [reproduction guide](reproducibility.md) to prepare the public research data.
