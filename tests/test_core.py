import numpy as np
import pytest
from nodules.core import *

def test_window():
    assert window_hu([-2000,-1000,-300,400,1000]).tolist()==[0,0,128,255,255]

def test_split():
    ids=[str(i) for i in range(20)]+["0"]
    split=patient_split(ids)
    assert len(split)==20 and set(split.values())=={"train","val","test"}
    assert split==patient_split(reversed(ids))

def test_group_and_physical_geometry():
    b=[Box(0,1,2,5,8,.8),Box(1,1,2,5,8,.9),Box(1,30,30,35,35,.2)]
    findings=group_boxes(b,(2,1,2))
    assert len(findings)==1
    assert findings[0].diameter_mm==8
    assert findings[0].confidence==.9

def test_froc_duplicates():
    f=group_boxes([Box(0,0,0,4,4)],(1,1,1))[0]
    m=evaluate_studies([([f,f],[f]),([],[])],(.5,))[0]
    assert (m["tp"],m["fp"],m["fn"],m["fp_per_scan"])==(1,1,0,.5)

def test_label_clips_and_rejects():
    s=yolo_label(Box(0,-1,2,10,8),10,10,["nodule"])
    assert list(map(float,s.split()))==[0,.5,.5,1,.6]
    with pytest.raises(ValueError): yolo_label(Box(0,11,2,12,8),10,10,["nodule"])

def test_demo():
    v,s,r,p=synthetic_study()
    assert v.shape==(24,128,128)
    metrics=evaluate_studies([(group_boxes(p,s),group_boxes(r,s,min_slices=1))])
    assert metrics[0]["tp"]==2 and metrics[0]["fp"]==1

def test_xml_consensus(tmp_path):
    from nodules.lidc import read_annotations
    roi="<roi><imageZposition>0</imageZposition><inclusion>TRUE</inclusion>" + "".join(
        f"<edgeMap><xCoord>{x}</xCoord><yCoord>{y}</yCoord></edgeMap>" for x,y in [(2,2),(8,2),(8,8),(2,8)]) + "</roi>"
    session="<readingSession><unblindedReadNodule>"+roi+"</unblindedReadNodule></readingSession>"
    xml=tmp_path/"example.xml"
    xml.write_text("<LidcReadMessage><ResponseHeader><SeriesInstanceUid>1.2.3</SeriesInstanceUid></ResponseHeader>"+session*2+"</LidcReadMessage>")
    assert len(read_annotations(xml,np.array([0.]),(1,1,1),series_uid="1.2.3"))==1
    with pytest.raises(ValueError): read_annotations(xml,np.array([0.]),(1,1,1),series_uid="9")

def test_slice_context_and_inference_channel_order():
    v=np.array([np.full((2,3),h) for h in [-1000,-300,400]])
    rgb=slice_rgb(v,1,"2.5d")
    assert rgb.shape==(2,3,3) and rgb.dtype==np.uint8
    assert rgb[0,0].tolist()==[0,128,255]
    assert slice_rgb(v,0,"2.5d")[0,0].tolist()==[0,0,128]
    assert slice_rgb(v,2,"2.5d")[0,0].tolist()==[128,255,255]
    assert slice_rgb(v,1)[0,0].tolist()==[128,128,128]
    bgr=slice_bgr(v,1,"2.5d")
    assert bgr.flags.c_contiguous and bgr[0,0].tolist()==[255,128,0]
    with pytest.raises(IndexError): slice_rgb(v,3)
    with pytest.raises(ValueError): slice_rgb(v,1,"unknown")
