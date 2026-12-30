"""Optional YOLOv8 adapter. Requires locally supplied trained weights."""
from .core import Box,window_hu

def predict(volume, weights, confidence=.1, device="cpu"):
    from ultralytics import YOLO
    model=YOLO(str(weights))
    out=[]
    for z,slice_hu in enumerate(volume):
        image=window_hu(slice_hu)
        rgb=image[:,:,None].repeat(3,axis=2)
        result=model.predict(rgb,imgsz=640,conf=confidence,device=device,verbose=False)[0]
        for xyxy,score in zip(result.boxes.xyxy.cpu().tolist(),result.boxes.conf.cpu().tolist()):
            out.append(Box(z,*xyxy,float(score)))
    return out
