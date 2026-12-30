"""Interactive local research viewer for previously obtained public validation CT data."""
from pathlib import Path
import streamlit as st
from nodules.research_viewer import get_cases, run_validation_case, draw_slice

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title="Lung nodule detection | Research viewer",layout="wide")
st.title("Lung nodule detection")
st.caption("2D / 2.5D CT research • Frozen 2.5D candidate detector")
st.warning("Research and education only. Uses public de-identified LIDC-IDRI validation studies, not patient uploads. Predictions can miss references or flag unrelated structures; this is not a diagnostic or clinical tool.")

weights=ROOT/"runs/detect/runs/expanded_25d/weights/best.pt"
try:
    rows=get_cases(ROOT)
except (OSError,ValueError,KeyError):
    st.info("The real-data viewer needs your locally prepared validation manifest and frozen split. See docs/local-viewer.md. Run app.py for the synthetic demo without CT files.")
    st.stop()

with st.sidebar:
    st.header("Research case")
    case=st.selectbox("Validation study",list(range(len(rows))),format_func=lambda i:f"Validation study {i+1:02d}")
    device=st.selectbox("Inference device",["mps","cpu"],help="MPS uses an Apple GPU; CPU is slower.")
    st.caption("Frozen inference floor 0.05; grouped-candidate threshold 0.10. Independent test data is unavailable in this viewer.")
    run=st.button("Run 2.5D detection",type="primary",disabled=not weights.is_file(),use_container_width=True)
    if not weights.is_file():
        st.error("The trained checkpoint is not present locally. It is intentionally not distributed on GitHub.")

key=(case,device)
if run:
    st.session_state.pop("viewer_result",None)
    st.session_state.pop("viewer_case",None)
    try:
        with st.spinner("Reading axial CT and running the detector on each slice. This may take a few minutes."):
            result=run_validation_case(ROOT,case,device)
    except Exception as exc:
        # Do not display a machine-specific path, CT data, or other private details.
        st.error(f"Local inference could not complete ({type(exc).__name__}). Verify your data and checkpoint; try CPU if MPS is unavailable.")
    else:
        st.session_state["viewer_result"]=result
        st.session_state["viewer_case"]=key
if st.session_state.get("viewer_case")!=key:
    st.subheader("Try the trained model")
    st.write("Choose one of your eight validation studies, then select **Run 2.5D detection**. The frozen checkpoint reads each slice together with its neighboring axial slices.")
    st.info("The viewer displays grouped candidate detections on the CT and allows comparison with reader-consensus reference boxes. A lack of candidates does not mean a scan is normal.")
    st.stop()

result=st.session_state["viewer_result"]
volume=result["volume"]; findings=result["findings"]; refs=result["references"]
st.subheader(f"Validation study {case+1:02d}")
a,b,c=st.columns(3)
a.metric("Axial slices",len(volume))
b.metric("Grouped candidates",len(findings))
c.metric("Frozen threshold",f'{result["selection"]["confidence_threshold"]:.2f}')
left,right=st.columns([3,2],gap="large")
with right:
    st.subheader("Explore candidates")
    slider_key=f"research_slice_{case}_{device}"
    if findings:
        candidate=st.selectbox("Candidate",range(len(findings)),format_func=lambda i:f"Candidate {i+1} · score {findings[i].confidence:.2f}",key=f"research_candidate_{case}_{device}")
        f=findings[candidate]
        first=min(b.z for b in f.boxes); last=max(b.z for b in f.boxes)
        st.write(f"**Slices:** {first+1}–{last+1}")
        st.caption("Score is a detector confidence, not a calibrated probability of cancer.")
        def jump():
            st.session_state[slider_key]=(first+last)//2
        st.button("Jump to candidate",on_click=jump,use_container_width=True)
        st.markdown("**Approximate in-plane box diameter**")
        st.write(f"{f.diameter_mm:.1f} mm")
        st.caption("Box-derived estimate; not a clinical measurement.")
        st.dataframe([{"Candidate":i+1,"Score":round(f.confidence,3),
                      "Slices":f"{min(b.z for b in f.boxes)+1}–{max(b.z for b in f.boxes)+1}"}
                     for i,f in enumerate(findings)],hide_index=True,use_container_width=True)
    else:
        st.info("No grouped candidates at this operating point. This is not evidence of disease absence.")
    st.divider()
    st.subheader("Overlays")
    show_pred=st.checkbox("Model candidates (amber)",value=True)
    show_ref=st.checkbox("Consensus reference boxes (green)",value=False)
    st.caption("Reference boxes are research annotations from multiple readers, not clinical ground truth.")
with left:
    z=st.slider("Axial slice",0,len(volume)-1,len(volume)//2,key=slider_key)
    img=draw_slice(volume,z,findings,refs,show_pred,show_ref)
    st.image(img,caption=f"Axial slice {z+1} of {len(volume)} • lung window",use_container_width=True)
st.caption("All CT data, weights and predictions stay local. The interactive result is for exploration, not a new evaluation benchmark.")
