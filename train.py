import argparse
def main():
    p=argparse.ArgumentParser()
    p.add_argument("dataset")
    p.add_argument("--weights",default="yolov8n.pt")
    p.add_argument("--device",default="cpu")
    p.add_argument("--epochs",type=int,default=50)
    p.add_argument("--batch",type=int,default=4)
    a=p.parse_args()
    from ultralytics import YOLO
    YOLO(a.weights).train(data=a.dataset,imgsz=640,epochs=a.epochs,batch=a.batch,
                          device=a.device,seed=42,project="runs",name="nodule_detector",
                          deterministic=True,patience=15)
if __name__=="__main__":
    main()
