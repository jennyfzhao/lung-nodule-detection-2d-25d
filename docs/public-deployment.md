# Public portfolio demo and local live detection

## Public app (no installation for visitors)

**[Open the deployed public Streamlit app](https://jennyfzhao-lung-nodule-detection.streamlit.app/)** — no sign-in required. The app may take a moment to start after inactivity.

The public Streamlit app (`public_app.py`) replays cropped screenshots of genuine historical V1 frozen model outputs from validation study 02, shows alternate model/reference overlays, and presents both historical results and the V2.4 paired independent test. The currently deployed public app replays results without inference. Its Live research inference tab offers a [52-second walkthrough](demo/fastapi-live-demo.mp4) of the local authenticated FastAPI service. No cloud backend is connected. The separate [local FastAPI setup](fastapi-demo.md) enables live inference on approved validation scans only. The public interface does not accept uploads, collect medical data, or expose checkpoints. The two recorded candidate views are not full CT volumes or new benchmarks. The source images are attributed in [the demonstration gallery](demo/).

Deploy from [Streamlit Community Cloud](https://share.streamlit.io/) using the public repository `jennyfzhao/lung-nodule-detection-2d-25d`, branch `main`, and main file path `public_app.py`. No secrets or private-repository authorization are needed for replay mode; the optional API requires server-side connection secrets. See [official deployment instructions](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).

To run the same public app locally:

```bash
pip install -r requirements.txt
python -m streamlit run public_app.py --server.address 127.0.0.1
```

## Local Streamlit + FastAPI (approved validation studies)

[Follow the two-service local setup](fastapi-demo.md). This app runs the frozen V1 and V2.4 checkpoints against a server-controlled allowlist of approved validation cases; the public dashboard does not have access to the backend.

## Local live CT upload

For experimental inference on new public de-identified LIDC-IDRI series, use the training environment and the original local repository with the frozen checkpoint (V2.4 is the default; V1 is available as a comparison):

```bash
conda activate lung-nodule
python -m streamlit run live_app.py --server.address 127.0.0.1
```

1. Obtain a public de-identified CT series from the [authorized LIDC-IDRI collection](https://www.cancerimagingarchive.net/collection/lidc-idri/). Do not use personal, hospital, or identifiable scans.
2. ZIP the DICOM slice files for one standard 512×512 axial CT series. The upload cap is 200 MiB compressed, 400 MiB uncompressed, at most 700 axial slices. Multiple-series archives and irregular geometry are rejected.
3. Optionally upload the corresponding LIDC XML annotations separately (must match the series UID).
4. Confirm the research-data restrictions, choose CPU or MPS, and run the detector. Review grouped candidates and separate model/reference boxes.
5. With a valid XML, the app reports one-study exploratory matching metrics. Without XML it reports candidates only; no sensitivity or precision is inferred. The archived validation and independent test metrics remain separate and unchanged.

The app verifies the selected private checkpoint, both frozen splits, and validation artifact fingerprints. It rejects known independent-test LIDC IDs from either cohort and only accepts LIDC-style research identifiers; identifier checks are **not** a de-identification guarantee. Users must verify the source and upload no private data. Uploaded archive members are copied into a temporary directory and removed after each run; processed results remain in the local browser session until cleared. Do not deploy `live_app.py` to the public cloud or bind it to a public network interface. It is a research prototype, not a diagnostic system. Weights remain private.
