"""Private FastAPI backend for the public-research Streamlit interface."""
import hmac
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from nodules.api_inference import MODELS, load_cases, run_case
from nodules.api_jobs import Busy, Jobs

ROOT = Path(__file__).resolve().parent


def create_app(root=ROOT, *, token=None, cases=None, runner=None, cooldown=10):
    root = Path(root)

    @asynccontextmanager
    async def lifespan(app):
        secret = token or os.getenv("NODULE_API_TOKEN")
        if not secret:
            secret = (root/"data/api_token.txt").read_text().strip()
        if len(secret) < 32:
            raise RuntimeError("A private API token of at least 32 characters is required")
        approved = load_cases(root) if cases is None else cases
        device = os.getenv("NODULE_API_DEVICE", "cpu")
        if device not in ("cpu", "mps"):
            raise RuntimeError("Unsupported device")
        app.state.token = secret
        app.state.cases = approved
        app.state.jobs = Jobs(runner or (lambda case, model: run_case(root, approved[case], model, device)), cooldown=cooldown)
        try:
            yield
        finally:
            app.state.jobs.close()

    app = FastAPI(title="LIDC research inference", version="1.0", lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url=None)

    def authorize(authorization: str = Header(default="")):
        if not hmac.compare_digest(authorization.encode(), ("Bearer "+app.state.token).encode()):
            raise HTTPException(401, "Authorization required")

    @app.get("/v1/cases", dependencies=[Depends(authorize)])
    def list_cases():
        return {"cases": [{"id": k, "label": f"Approved validation study {i:02d}"}
                          for i, k in enumerate(app.state.cases, 1)], "models": MODELS}

    @app.post("/v1/jobs/{case_id}/{model}", status_code=202, dependencies=[Depends(authorize)])
    def start(case_id: str, model: str):
        if case_id not in app.state.cases or model not in MODELS:
            raise HTTPException(404, "Unknown case or model")
        try:
            job, reused = app.state.jobs.submit(case_id, model)
        except Busy:
            raise HTTPException(429, "Inference busy; try again later", headers={"Retry-After": "10"})
        return {"job_id": job, "reused": reused}

    @app.get("/v1/jobs/{job_id}", dependencies=[Depends(authorize)])
    def status(job_id: str):
        item = app.state.jobs.get(job_id)
        if item is None:
            raise HTTPException(404, "Job expired or not found")
        return item

    return app


app = create_app()
