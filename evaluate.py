"""Evaluate phantom or held-out real manifest with a trained detector."""
import argparse,csv,json
from nodules.core import group_boxes,evaluate_studies,synthetic_study

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--manifest",help="A held-out validation or test-only CSV")
    p.add_argument("--weights")
    p.add_argument("--device",default="cpu")
    p.add_argument("--input-mode",choices=["2d","2.5d"],default="2d")
    a=p.parse_args()
    studies=[]
    if a.manifest:
        if not a.weights:
            p.error("--weights required for real evaluation")
        from nodules.dicom_io import read_ct
        from nodules.lidc import read_annotations
        from nodules.detector import predict
        for row in csv.DictReader(open(a.manifest)):
            vol,s,z,uid=read_ct(row["dicom_dir"],row.get("series_uid") or None)
            refs=read_annotations(row["xml_path"],z,s,series_uid=uid)
            preds=predict(vol,a.weights,confidence=.05,device=a.device,input_mode=a.input_mode)
            studies.append((group_boxes(preds,s),group_boxes(refs,s,min_slices=1)))
        kind="held-out manifest (caller responsible for split)"
    else:
        _,s,refs,preds=synthetic_study()
        studies=[(group_boxes(preds,s),group_boxes(refs,s,min_slices=1))]
        kind="synthetic scripted detections; NOT model performance"
    print(json.dumps({"mode":kind,"input_mode":a.input_mode,"metrics":evaluate_studies(studies)},indent=2))
if __name__=="__main__":
    main()
