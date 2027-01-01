"""Optional YOLOv8 adapter. Requires locally supplied trained weights."""
from .core import Box,slice_bgr

def predict(volume, weights, confidence=.1, device="cpu", input_mode="2d", imgsz=640):
    from ultralytics import YOLO
    model=YOLO(str(weights))
    out=[]
    for z in range(len(volume)):
        image=slice_bgr(volume,z,input_mode)
        result=model.predict(image,imgsz=imgsz,conf=confidence,device=device,verbose=False)[0]
        for xyxy,score in zip(result.boxes.xyxy.cpu().tolist(),result.boxes.conf.cpu().tolist()):
            out.append(Box(z,*xyxy,float(score)))
    return out
