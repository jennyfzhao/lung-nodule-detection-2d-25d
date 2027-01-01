import threading
import time

import pytest

from nodules.api_jobs import Busy, Jobs


def test_jobs_deduplicate_and_bound():
    release = threading.Event()
    jobs = Jobs(lambda case, model: (release.wait(3), {"model": model})[1], cooldown=0)
    try:
        job, reused = jobs.submit("case-01", "v24")
        assert not reused
        assert jobs.submit("case-01", "v24") == (job, True)
        with pytest.raises(Busy):
            jobs.submit("case-01", "v1")
        release.set()
        for _ in range(100):
            if jobs.get(job)["status"] == "complete":
                break
            time.sleep(.01)
        assert jobs.get(job)["result"] == {"model": "v24"}
        assert jobs.submit("case-01", "v24") == (job, True)
    finally:
        release.set()
        jobs.close()


def test_authenticated_api():
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    from inference_api import create_app
    token = "t"*32
    headers = {"Authorization": "Bearer "+token}
    cases = {"case-01": {"patient_id": "private-id", "dicom_dir": "private-path"}}
    app = create_app(token=token, cases=cases,
                     runner=lambda case, model: {"model": model, "research_only": True}, cooldown=0)
    with TestClient(app) as client:
        assert client.get("/v1/cases").status_code == 401
        catalog = client.get("/v1/cases", headers=headers)
        assert catalog.status_code == 200
        assert "private" not in catalog.text
        assert client.post("/v1/jobs/unapproved/v24", headers=headers).status_code == 404
        assert client.post("/v1/jobs/case-01/unknown", headers=headers).status_code == 404
        assert client.post("/v1/upload", headers=headers).status_code == 404
        response = client.post("/v1/jobs/case-01/v24", headers=headers)
        assert response.status_code == 202
        job = response.json()["job_id"]
        assert client.get(f"/v1/jobs/{job}").status_code == 401
        for _ in range(100):
            state = client.get(f"/v1/jobs/{job}", headers=headers).json()
            if state["status"] == "complete":
                break
            time.sleep(.01)
        assert state["result"] == {"model": "v24", "research_only": True}
        assert client.post("/v1/jobs/case-01/v24", headers=headers).json()["reused"]


def test_failure_is_sanitized():
    def fail(*args):
        raise RuntimeError("sensitive path")
    jobs = Jobs(fail, cooldown=0)
    try:
        job, _ = jobs.submit("case-01", "v24")
        for _ in range(100):
            state = jobs.get(job)
            if state["status"] == "failed":
                break
            time.sleep(.01)
        assert state["status"] == "failed"
        assert "sensitive" not in str(state)
    finally:
        jobs.close()


def test_allowlist_excludes_test(tmp_path):
    import json
    from nodules.api_inference import load_cases
    old = tmp_path/"experiments/cohorts"
    new = tmp_path/"experiments/v2-004-cohort-expansion"
    data = tmp_path/"data"
    for p in (old, new, data):
        p.mkdir(parents=True)
    patient = "LIDC-IDRI-0001"
    (old/"expanded_split.json").write_text(json.dumps({patient: "val"}))
    (new/"cohort-split.json").write_text(json.dumps({patient: "test"}))
    (data/"api_cases.csv").write_text("patient_id,series_uid,dicom_dir,xml_path\n"+patient+",1.2.3,/private,/private.xml\n")
    with pytest.raises(ValueError, match="validation"):
        load_cases(tmp_path)
