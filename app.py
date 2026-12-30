"""Local research-only review interface; synthetic data by default."""
import streamlit as st
from PIL import Image,ImageDraw
from nodules.core import synthetic_study,group_boxes,window_hu

st.set_page_config(page_title="Lung nodule research",layout="wide")
st.title("Lung nodule research")
st.warning("Synthetic demonstration only. Not for clinical use, diagnosis, or treatment.")
volume,spacing,_,predictions=synthetic_study()
findings=group_boxes(predictions,spacing)
if "decisions" not in st.session_state:
    st.session_state.decisions={}
mode=st.sidebar.radio("View",["Reviewer","Accepted findings"])
accepted=[(i,f) for i,f in enumerate(findings) if st.session_state.decisions.get(i)=="Accept"]
visible=list(enumerate(findings)) if mode=="Reviewer" else accepted
left,right=st.columns([3,2])
with left:
    z=st.slider("Axial slice",0,len(volume)-1,8)
    img=Image.fromarray(window_hu(volume[z])).convert("RGB").resize((512,512))
    draw=ImageDraw.Draw(img)
    sy=512/volume.shape[1]; sx=512/volume.shape[2]
    for i,f in visible:
        for b in f.boxes:
            if b.z==z:
                draw.rectangle((b.x1*sx,b.y1*sy,b.x2*sx,b.y2*sy),outline="#f2bf69",width=2)
                draw.text((b.x1*sx,b.y1*sy-12),f"#{i+1}",fill="#f2bf69")
    st.image(img,caption=f"Slice {z+1} • artificial CT phantom")
with right:
    st.subheader("Candidate findings" if mode=="Reviewer" else "Accepted findings")
    if not visible:
        st.info("No findings accepted in this demo.")
    for i,f in visible:
        with st.container(border=True):
            st.write(f"**Finding {i+1}**")
            st.write(f"Approx. in-plane diameter: {f.diameter_mm:.1f} mm")
            st.write(f"Ellipsoid estimate: {f.volume_mm3:.1f} mm³")
            if mode=="Reviewer":
                st.caption(f"Scripted detection score: {f.confidence:.2f}")
                st.session_state.decisions[i]=st.radio("Review",["Pending","Accept","Reject"],
                    index=["Pending","Accept","Reject"].index(st.session_state.decisions.get(i,"Pending")),
                    key=f"decision-{i}",horizontal=True)
    if mode=="Accepted findings":
        st.subheader("About the findings")
        question=st.selectbox("Choose an explanation",["How many findings are accepted?","What is a nodule?","What do the measurements mean?"])
        if question.startswith("How"):
            st.write(f"The reviewer accepted {len(accepted)} simulated findings in this artificial scan.")
        elif question.startswith("What is"):
            st.write("A nodule is a small rounded area seen in imaging. This example is simulated and cannot tell whether a real nodule is cancer.")
        else:
            st.write("The displayed diameter and volume are rough geometric estimates from bounding boxes, not clinical measurements.")
