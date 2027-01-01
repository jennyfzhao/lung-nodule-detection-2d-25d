"""Archived model outputs and optional allowlisted research inference."""
from pathlib import Path
import json
import streamlit as st
from nodules.api_panel import render

ROOT = Path(__file__).resolve().parent
DEMO = ROOT/"docs/demo"
st.set_page_config(page_title="2D / 2.5D Lung Nodule Research", layout="wide")
st.title("CT lung nodule detection")
st.caption("Jenny Zhao · Biomedical ML research · 2D versus adjacent-slice 2.5D YOLOv8n")
st.warning("Research prototype only — not a diagnostic or clinical tool. Archived outputs are always available. Live model inference requires the local FastAPI service and approved validation studies. No personal CT uploads.")
explore, live, results, methods = st.tabs(["Explore detector results", "Live research inference", "Validation & independent test", "Methods & reproduce"])
with live:
    render(ROOT)
    with st.expander("Watch the local Streamlit + FastAPI inference walkthrough", expanded=False):
        st.caption("Actual local V1 and V2.4 inference screen captures; not a continuous screen recording. The public dashboard does not run inference.")
        st.video(str(DEMO/"fastapi-live-demo.mp4"))
        st.link_button("Local setup and API documentation", "https://github.com/jennyfzhao/lung-nodule-detection-2d-25d/blob/main/docs/fastapi-demo.md")
with explore:
    st.subheader("Historical V1 model output · validation study 02")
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
    st.subheader("V2.4 · new independent paired test")
    experiment=ROOT/"experiments/v2-004-cohort-expansion"
    paired=json.loads((experiment/"independent-test.json").read_text())
    validation=json.loads((experiment/"validation.json").read_text())
    v1,v24=(paired["models"][k]["metrics"] for k in ("v1","v24"))
    a,b,c=st.columns(3)
    a.metric("V2.4 sensitivity",f'{v24["sensitivity"]:.1%}',f'{(v24["sensitivity"]-v1["sensitivity"])*100:+.2f} pp vs V1')
    b.metric("V2.4 precision",f'{v24["precision"]:.1%}')
    c.metric("V2.4 unmatched predictions / scan",f'{v24["fp_per_scan"]:.2f}')
    st.caption("Same 25 new test studies, 71 reference lesions, both checkpoints and threshold 0.10 frozen before testing.")
    st.dataframe([{"Model":label,"Matched":m["tp"],"Missed":m["fn"],"Unmatched predictions":m["fp"],"Sensitivity":f'{m["sensitivity"]:.1%}',"Precision":f'{m["precision"]:.1%}',"FP/scan":m["fp_per_scan"]} for label,m in [("V1",v1),("V2.4",v24)]],hide_index=True)
    st.subheader("Sensitivity by reference size")
    st.bar_chart([{"Diameter":k,"V1":paired["models"]["v1"]["size_strata"][k]["sensitivity"],"V2.4":paired["models"]["v24"]["size_strata"][k]["sensitivity"]} for k in ("<6 mm","6–<10 mm",">=10 mm")],x="Diameter",y=["V1","V2.4"],stack=False)
    st.dataframe([{"Approximate diameter":k,"V1 matched":f'{x["matched"]}/{x["matched"]+x["missed"]}',"V2.4 matched":f'{y["matched"]}/{y["matched"]+y["missed"]}'} for k in paired["models"]["v1"]["size_strata"] for x,y in [(paired["models"]["v1"]["size_strata"][k],paired["models"]["v24"]["size_strata"][k])]],hide_index=True)
    st.info("Modest descriptive improvement; the larger-nodule stratum declined. V2.4 missed 29 of 71 reference lesions. No statistical significance or clinical validity established.")
    st.subheader("Paired validation and research decisions")
    st.dataframe([{"Cohort":part.replace("_"," "),"Model":name.upper(),"Matched":f'{m["tp"]}/{m["tp"]+m["fn"]}',"Sensitivity":f'{m["sensitivity"]:.1%}',"FP/scan":round(m["fp_per_scan"],3)} for part in ("original_validation","fresh_validation","combined_validation") for name in ("v1","v24") for m in [validation["models"][name][part]["operating_points"][0]]],hide_index=True)
    st.caption("The 50-epoch, higher-resolution, and larger-architecture follow-ups did not improve the original low-threshold operating point. Increasing training from 33 to 91 patients was the selected follow-up.")
    st.divider()
    st.subheader("Historical V1 · original 8-patient test")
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
    st.markdown("V1: 49 public LIDC-IDRI subjects → patient-level split (33 train / 8 validation / 8 test) → compare 2D and 2.5D models → freeze model and threshold → independent test.")
    st.markdown("V2.4: 120 additional acquisitions → 98 eligible → 91 train / 23 validation / 25 new test (original test excluded). Both checkpoints evaluated on the same new test after validation selection.")
    st.image(str(ROOT/"docs/figures/context-input.svg"))
    st.markdown("**Live detector:** The separate local application accepts authorized public research CT series and optional matching XML annotations. It runs the private frozen checkpoint and keeps files on the local machine. The local FastAPI service runs approved research scans using private checkpoints. The current public app replays archived outputs and provides demonstration videos; it has no hosted inference, CT upload or checkpoint.")
    st.link_button("GitHub repository", "https://github.com/jennyfzhao/lung-nodule-detection-2d-25d")
    st.link_button("Local upload instructions", "https://github.com/jennyfzhao/lung-nodule-detection-2d-25d/blob/main/docs/public-deployment.md")
    st.markdown("Data: Armato III et al. (2015), *Data From LIDC-IDRI*, [TCIA](https://doi.org/10.7937/K9/TCIA.2015.LO9QL9SX), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Rendered images include project overlays and are cropped screenshots. Full attribution in the [demonstration gallery](https://github.com/jennyfzhao/lung-nodule-detection-2d-25d/tree/main/docs/demo).")
