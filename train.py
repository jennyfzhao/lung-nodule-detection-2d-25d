import argparse
def main():
    p=argparse.ArgumentParser()
    p.add_argument("dataset")
    p.add_argument("--weights",default="yolov8n.pt")
    p.add_argument("--device",default="cpu")
    p.add_argument("--epochs",type=int,default=50)
    p.add_argument("--batch",type=int,default=4)
    p.add_argument("--imgsz",type=int,default=640,help="Square network input size (multiple of 32)")
    p.add_argument("--name",default="nodule_detector")
    p.add_argument("--input-mode",choices=["2d","2.5d"],default="2d")
    a=p.parse_args()
    if a.imgsz <= 0 or a.imgsz % 32:
        p.error("--imgsz must be a positive multiple of 32")
    from ultralytics import YOLO
    # Hue/saturation transforms would mix the anatomical meaning of RGB channels.
    # Value augmentation is retained, as in the grayscale baseline.
    options={"hsv_h":0.0,"hsv_s":0.0,"bgr":0.0} if a.input_mode=="2.5d" else {}
    YOLO(a.weights).train(data=a.dataset,imgsz=a.imgsz,epochs=a.epochs,batch=a.batch,
                          device=a.device,seed=42,project="runs",name=a.name,
                          deterministic=True,patience=15,**options)
if __name__=="__main__":
    main()
