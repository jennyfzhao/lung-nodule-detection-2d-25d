"""Streamlit client for the optional authenticated research inference service."""
import base64
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

import streamlit as st


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def config(root):
    def setting(key):
        if os.getenv(key):
            return os.environ[key]
        try:
            return st.secrets.get(key, "")
        except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
            return ""
    url = setting("NODULE_API_URL").rstrip("/")
    if not url:
        return None
    parts = urlsplit(url)
    local = parts.scheme == "http" and parts.hostname in ("127.0.0.1", "localhost", "::1")
    if not (local or parts.scheme == "https") or not parts.hostname or parts.username or parts.password or parts.query or parts.fragment:
        raise ValueError("API URL must be loopback HTTP or HTTPS")
    token = setting("NODULE_API_TOKEN")
    if not token and local:
        token = (Path(root)/"data/api_token.txt").read_text().strip()
    if len(token) < 32:
        raise ValueError("API token not configured")
    return url, token


def request(settings, path, method="GET"):
    url, token = settings
    req = Request(url+path, method=method, headers={"Authorization": "Bearer "+token})
    try:
        with build_opener(NoRedirect()).open(req, timeout=10) as response:
            data = response.read(12*1024**2+1)
            if len(data) > 12*1024**2:
                raise ValueError("Response exceeds limit")
            return json.loads(data)
    except HTTPError as e:
        raise RuntimeError(f"Research service returned HTTP {e.code}.") from None
    except (URLError, TimeoutError, ValueError):
        raise RuntimeError("Research service unavailable or invalid response.") from None


def render(root):
    st.subheader("Live research inference")
    st.caption("Run the frozen detector on selected public LIDC-IDRI validation scans. No uploads, personal CTs, or independent-test access.")
    try:
        settings = config(root)
    except (OSError, ValueError):
        st.info("Live research API configuration is incomplete. Archived results remain available.")
        return
    if settings is None:
        st.info("Public demo mode: live inference is available locally only. Watch the walkthrough below to see both trained models running, or explore the archived results.")
        return
    try:
        catalog = request(settings, "/v1/cases")
    except RuntimeError as exc:
        st.warning(str(exc))
        return
    labels = {c["id"]: c["label"] for c in catalog["cases"]}
    case = st.selectbox("Approved research scan", list(labels), format_func=labels.get)
    model = st.selectbox("Frozen checkpoint", list(reversed(catalog["models"])),
                         format_func=lambda m: {"v1": "V1 · original 2.5D", "v24": "V2.4 · expanded cohort"}[m])
    if st.button("Run research inference", type="primary"):
        try:
            queued = request(settings, f"/v1/jobs/{case}/{model}", "POST")
            st.session_state["research_api_job"] = (queued["job_id"], case, model, queued["reused"])
        except RuntimeError as exc:
            st.warning(str(exc))
    if "research_api_job" not in st.session_state:
        return
    job, selected_case, selected_model, reused = st.session_state["research_api_job"]
    st.caption(f"Requested: {labels.get(selected_case, selected_case)} · {selected_model.upper()}." +
               (" Reused an existing recent job." if reused else " New inference request."))
    st.button("Refresh inference status")
    try:
        state = request(settings, f"/v1/jobs/{job}")
    except RuntimeError as exc:
        st.warning(str(exc))
        return
    if state["status"] == "running":
        st.info("Inference is running on the backend. Use Refresh inference status to check progress.")
        return
    if state["status"] == "failed":
        st.error(state["message"])
        return
    result = state["result"]
    a, b, c = st.columns(3)
    a.metric("Axial slices", result["slices"])
    b.metric("Grouped candidates", result["candidate_count"])
    c.metric("Frozen threshold", f'{result["threshold"]:.2f}')
    st.write("**Candidate previews**")
    for preview in result["previews"]:
        st.image(base64.b64decode(preview["png_base64"]), caption=f'Axial index {preview["slice"]} · amber: prediction; green: reader reference')
    st.caption("Up to five candidate views (or a central slice if none); up to 100 candidate rows. Scores are not probabilities of cancer.")
    st.dataframe(result["candidates"], hide_index=True)
    st.subheader("One-study exploratory matching")
    m = result["metrics"]
    a,b,c = st.columns(3)
    a.metric("Matched references", m["tp"])
    b.metric("Missed references", m["fn"])
    c.metric("Unmatched predictions", m["fp"])
    st.caption("This is one validation example, not an independent test or clinical result. See the Validation & independent test tab for frozen cohort metrics.")
