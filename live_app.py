"""Local research-only LIDC-IDRI upload and frozen 2.5D inference."""
from pathlib import Path
import json
import streamlit as st
from nodules.live_upload import run_upload
from nodules.research_viewer import draw_slice

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="Lung nodule | Local research upload", layout="wide")
st.title("Lung nodule detection — local research upload")
st.warning("Research and education only. Not for diagnosis, treatment, or patient care. Use only public, de-identified LIDC-IDRI studies. Never upload personal medical scans. This viewer is intended to run on localhost.")
st.caption("Frozen 2.5D YOLOv8n · confidence floor 0.05 · grouped threshold 0.10 · reference match radius 5 mm")
with st.sidebar:
    st.header("Research data")
    model = st.selectbox("Frozen model", ["v24", "v1"], format_func=lambda x: {"v24":"V2.4 · 91 training patients", "v1":"V1 · 33 training patients"}[x])
    run = "expanded_25d_v24" if model == "v24" else "expanded_25d"
    weights = ROOT/"runs/detect/runs"/run/"weights/best.pt"
    if not weights.is_file():
        st.error("The selected private checkpoint is not available. See docs/public-deployment.md.")
    ct = st.file_uploader("One public LIDC-IDRI CT series (ZIP)", type=["zip"])
    xml = st.file_uploader("Optional matching LIDC XML annotation", type=["xml"])
    device = st.selectbox("Device", ["cpu", "mps"])
    confirmed = st.checkbox("I verified these files come from the public de-identified LIDC-IDRI research collection, contain no personal or identifiable data, and are not from the locked test partition.")
    go = st.button("Run frozen 2.5D detector", type="primary", disabled=not (ct and confirmed and weights.is_file()))
    if st.button("Clear previous results"):
        st.session_state.pop("upload_result", None)
        st.rerun()

if go:
    st.session_state.pop("upload_result", None)
    st.session_state.pop("upload_slice", None)
    try:
        with st.spinner("Reading the CT series and running frozen model inference. This may take several minutes."):
            st.session_state["upload_result"] = run_upload(ROOT, ct.getvalue(), xml.getvalue() if xml else None, device=device, model=model)
    except (OSError, ValueError, KeyError, RuntimeError, IndexError) as exc:
        st.error(f"Research inference could not complete ({type(exc).__name__}). Check archive format, public study identity, optional XML series match, checkpoint, and device.")
    except Exception:
        st.error("Inference could not complete. Check the environment and inputs; no medical interpretation is provided.")

result = st.session_state.get("upload_result")
if result is not None:
    st.info(f"Displayed results are from the last completed {result['model'].upper()} run. Run again after changing uploaded files or model.")
    vol, findings, refs = result["volume"], result["findings"], result["references"]
    a,b,c = st.columns(3)
    a.metric("Axial slices", len(vol)); b.metric("Grouped candidates", len(findings)); c.metric("Frozen threshold", "0.10")
    left,right = st.columns([3,2])
    with right:
        st.subheader("Candidate review")
        if findings:
            candidate=st.selectbox("Candidate", range(len(findings)), format_func=lambda i:f"Candidate {i+1} · score {findings[i].confidence:.3f}")
            f=findings[candidate]
            lo,hi=min(b.z for b in f.boxes),max(b.z for b in f.boxes)
            st.write(f"Slices {lo+1}–{hi+1} · approximate in-plane box diameter {f.diameter_mm:.1f} mm")
            st.button("Jump to candidate", on_click=lambda: st.session_state.update(upload_slice=(lo+hi)//2))
            st.dataframe([{"Candidate":i+1,"Score":round(x.confidence,3),"Slices":f"{min(b.z for b in x.boxes)+1}–{max(b.z for b in x.boxes)+1}"} for i,x in enumerate(findings)], hide_index=True)
        else:
            st.info("No grouped candidates at this threshold. This is not evidence of disease absence.")
        pred = st.checkbox("Model candidate boxes (amber)", value=True)
        ref = st.checkbox("Consensus reference boxes (green)", value=True, disabled=result["metrics"] is None)
        st.caption("Scores and box estimates are not clinical probabilities or measurements.")
    with left:
        z=st.slider("Axial slice", 0, len(vol)-1, len(vol)//2, key="upload_slice")
        st.image(draw_slice(vol,z,findings,refs,pred,ref), caption=f"Axial slice {z+1} of {len(vol)}", width=512)
    st.subheader("Optional annotation-based evaluation")
    if result["metrics"] is None:
        st.info("No reference file was supplied; sensitivity, precision, and unmatched predictions cannot be established from candidates alone.")
    else:
        m=result["metrics"]
        st.dataframe([{"Scope":"Uploaded study (exploratory)","Matched":m["tp"],"Missed":m["fn"],"Unmatched predictions":m["fp"],"Sensitivity":m["sensitivity"],"Precision":m["precision"]}],hide_index=True)
        st.caption("One-to-one center matching within 5 mm, not clinical ground truth. A single study is not an independent cohort benchmark.")
else:
    st.info("Upload one ZIP of axial DICOM slices from a public LIDC-IDRI study. Optionally provide its matching reader-annotation XML. Click Run frozen 2.5D detector.")

st.divider()
st.subheader("New independent paired test — 25 studies")
paired=json.loads((ROOT/"experiments/v2-004-cohort-expansion/independent-test.json").read_text())
st.dataframe([{"Model":label,"Studies":25,"Matched":m["tp"],"Missed":m["fn"],"Sensitivity":f'{m["sensitivity"]:.1%}',"Precision":f'{m["precision"]:.1%}',"FP/scan":m["fp_per_scan"]} for label,key in [("V1","v1"),("V2.4","v24")] for m in [paired["models"][key]["metrics"]]],hide_index=True)
st.subheader("Historical V1 benchmarks")
val=json.loads((ROOT/"experiments/final-selection.json").read_text())["validation_operating_point"]
test=json.loads((ROOT/"experiments/final-holdout/test_results.json").read_text())["metrics"]
st.dataframe([{"Partition":label,"Studies":8,"Matched":m["tp"],"Missed":m["fn"],"Sensitivity":f'{m["sensitivity"]:.1%}',"Precision":f'{m["precision"]:.1%}',"Unmatched predictions / scan":m["fp_per_scan"]} for label,m in [("Validation",val),("Independent test",test)]],hide_index=True)
st.caption("Archived metrics are fixed and never recomputed or combined with an uploaded study.")
