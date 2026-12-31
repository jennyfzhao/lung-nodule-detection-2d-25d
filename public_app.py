"""Public portfolio walkthrough: actual archived model output, no upload or inference."""
from pathlib import Path
import json
import streamlit as st

ROOT = Path(__file__).resolve().parent
DEMO = ROOT/"docs/demo"
st.set_page_config(page_title="2D / 2.5D Lung Nodule Research", layout="wide")
st.title("CT lung nodule detection")
st.caption("Jenny Zhao · Biomedical ML research · 2D versus adjacent-slice 2.5D YOLOv8n")
st.warning("Research prototype only — not a diagnostic or clinical tool. This public app replays archived outputs; it does not run inference or accept scans.")
explore, results, methods = st.tabs(["Explore detector results", "Validation & independent test", "Methods & reproduce"])
with explore:
    st.subheader("Real model output · validation study 02")
    a,b,c = st.columns(3)
    a.metric("Axial slices in study",109); b.metric("Grouped candidates",3); c.metric("Frozen threshold","0.10")
    left,right=st.columns([3,2])
    with right:
        selected=st.radio("Explore a recorded candidate", ["Candidate 1 · axial slice 68", "Candidate 2 · axial slice 48"])
        if selected.startswith("Candidate 1"):
            overlay=st.radio("Overlay", ["Model + consensus reference", "Model only", "Consensus reference only"])
            image={"Model + consensus reference":"both.jpg", "Model only":"model.jpg", "Consensus reference only":"reference.jpg"}[overlay]
            score,diameter,slices=0.948,8.7,"67–70"
        else:
            image="candidate2.jpg"
            score,diameter,slices=0.321,4.5,"48–49"
            st.caption("Only the combined overlay was captured for this candidate.")
        st.metric("Grouped detector score",f"{score:.3f}")
        st.write(f"Approximate in-plane box diameter: **{diameter:.1f} mm**")
        st.write(f"Candidate extent: slices {slices}")
        st.caption("A detector score is not a probability of cancer. Box estimates are not clinical measurements.")
        st.markdown("**Reported scores in this example**")
        st.dataframe([{"Candidate":1,"Score":0.948,"Slices":"67–70"},{"Candidate":2,"Score":0.321,"Slices":"48–49"},{"Candidate":3,"Score":0.124,"Slices":"40–41"}],hide_index=True)
    with left:
        st.image(str(DEMO/image),caption="Actual live viewer screen capture — amber: candidate box; green: reader-consensus reference.")
        st.caption("Only two recorded candidate slice views are displayed. This illustrative case is not a representative benchmark.")
    with st.expander("Watch the captioned research walkthrough"):
        st.video(str(DEMO/"research-viewer-demo.mp4"))
with results:
    st.subheader("Frozen 2.5D model evaluation")
    selection=json.loads((ROOT/"experiments/final-selection.json").read_text())
    test=json.loads((ROOT/"experiments/final-holdout/test_results.json").read_text())
    val=selection["validation_operating_point"]
    metrics=test["metrics"]
    a,b,c=st.columns(3)
    a.metric("Validation sensitivity",f'{val["sensitivity"]:.1%}')
    b.metric("Independent test sensitivity",f'{metrics["sensitivity"]:.1%}',f'{(metrics["sensitivity"]-val["sensitivity"])*100:.1f} percentage points')
    c.metric("Independent unmatched predictions / scan",f'{metrics["fp_per_scan"]:.2f}')
    rows=[{"Partition":name,"Scans":8,"Matched":m["tp"],"Missed":m["fn"],"Unmatched predictions":m["fp"],"Sensitivity":f'{m["sensitivity"]:.1%}',"Precision":f'{m["precision"]:.1%}'} for name,m in [("Validation",val),("Independent test",metrics)]]
    st.dataframe(rows,hide_index=True)
    st.image(str(ROOT/"experiments/final-holdout/validation_test_comparison.svg"))
    st.info("The independent test missed seven of 15 references. Small sample size and the generalization gap mean these results are exploratory, not clinical.")
with methods:
    st.subheader("Study workflow")
    st.markdown("49 public LIDC-IDRI subjects → patient-level split (33 train / 8 validation / 8 test) → compare 2D and 2.5D models → freeze model and threshold → independent test.")
    st.image(str(ROOT/"docs/figures/context-input.svg"))
    st.markdown("**Live detector:** The separate local application accepts authorized public research CT series and optional matching XML annotations. It runs the private frozen checkpoint and keeps files on the local machine. The public app intentionally has no CT upload or checkpoint.")
    st.link_button("GitHub repository", "https://github.com/jennyfzhao/lung-nodule-detection-2d-25d")
    st.link_button("Local upload instructions", "https://github.com/jennyfzhao/lung-nodule-detection-2d-25d/blob/main/docs/public-deployment.md")
    st.markdown("Data: Armato III et al. (2015), *Data From LIDC-IDRI*, [TCIA](https://doi.org/10.7937/K9/TCIA.2015.LO9QL9SX), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Rendered images include project overlays and are cropped screenshots. Full attribution in the [demonstration gallery](https://github.com/jennyfzhao/lung-nodule-detection-2d-25d/tree/main/docs/demo).")
