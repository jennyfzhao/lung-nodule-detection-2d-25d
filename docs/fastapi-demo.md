# Streamlit + FastAPI research demonstration

The interface and inference service are separate. Archived results remain available even when the API is not connected. The currently deployed public dashboard is replay-only; live inference has been verified locally for both models. [Watch the 52-second local walkthrough](demo/fastapi-live-demo.mp4) or [view screenshots](demo/).

```mermaid
flowchart LR
    A[Visitor] --> B[Streamlit interface]
    B -->|Authenticated API requests| C[FastAPI backend]
    C --> D[Approved validation scans]
    C --> E[Private frozen V1 and V2.4 checkpoints]
    C --> F[Grouped candidate previews and matching counts]
    F --> B
    G[Archived cohort results] --> B
```

## Local setup

Use the original training repository with its private weights, frozen artifacts and validation CT files.

```bash
conda activate lung-nodule
python -m pip install -r requirements-api.txt
python -m pytest -q
python configure_api_cases.py --case-index 1
```

Only run the configuration once: it refuses to replace the allowlist. The example selects zero-based validation index 1 (study 02); review its public provenance and previews before approving any hosted use. The private allowlist and token are stored in ignored `data/` files. Never commit or share them. To change the allowlist, manually remove only `data/api_cases.csv` and rerun with one to three reviewed indices.

Terminal 1 (macOS MPS, or omit the environment variable for CPU):

```bash
NODULE_API_DEVICE=mps python -m uvicorn inference_api:app --host 127.0.0.1 --port 8000 --workers 1
```

Terminal 2 (same repository and environment):

```bash
NODULE_API_URL=http://127.0.0.1:8000 python -m streamlit run public_app.py --server.address 127.0.0.1 --server.port 8502
```

Open http://127.0.0.1:8502 and select **Live research inference**. Choose V2.4 or V1 and the approved scan. Click **Run research inference**, then refresh until the result is ready. First inference may take time; identical requests reuse a recent result for up to 15 minutes. A single worker limits concurrent model execution. The one-study matching counts are separate from the archived validation and independent test tables.

## API contract

All routes require a private bearer token. The Streamlit server holds the token; visitors do not configure the API URL or token.

| Method | Route | Function |
|---|---|---|
| GET | /v1/cases | Approved aliases and frozen models |
| POST | /v1/jobs/{case_id}/{model} | Queue or reuse a research job |
| GET | /v1/jobs/{job_id} | Check status and retrieve bounded results |

No file upload, arbitrary file path or model URL endpoint exists. Both independent-test partitions are blocked; only allowlisted original validation studies are permitted. No raw DICOM, model weights, patient identifiers, or paths are returned. Preview PNGs are derived images with research overlays; review them before public hosting. LIDC-IDRI source attribution is in the [demonstration gallery](demo/). Research only, not clinical use.

## Future hosted backend (not deployed)

Keep the existing public Streamlit deployment in replay mode until a host is selected and tested. The separate backend requires a suitable private runtime, authorized public research scan files and private checkpoints mounted outside version control. Verify licensing and dataset attribution, preview de-identification, TLS, authentication, rate limits at the gateway, request size limits, timeouts, cost limits and logging controls before public access. Configure `NODULE_API_URL` (HTTPS) and `NODULE_API_TOKEN` in the Streamlit deployment's private secrets, and the same server-side token on the API. Use one worker. Do not deploy the unrestricted local upload app publicly. Local upload remains a separate research-only workflow.

Automated tests use stubbed inference; they do not establish medical effectiveness or replace the frozen independent test.
