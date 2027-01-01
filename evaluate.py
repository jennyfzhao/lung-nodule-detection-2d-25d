"""Evaluate phantom or held-out real manifest with a trained detector."""
import argparse,csv,json
from nodules.core import group_boxes,evaluate_studies,synthetic_study

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--manifest",help="A held-out validation or test-only CSV")
    p.add_argument("--weights")
    p.add_argument("--imgsz",type=int,default=640,help="Network input size used to train the checkpoint")
    p.add_argument("--validation-split",help="Frozen split JSON: require exactly the validation patients")
    p.add_argument("--device",default="cpu")
    p.add_argument("--input-mode",choices=["2d","2.5d"],default="2d")
    a=p.parse_args()
    if a.imgsz <= 0 or a.imgsz % 32:
        p.error("--imgsz must be a positive multiple of 32")
    if a.validation_split and not a.manifest:
        p.error("--validation-split requires --manifest")
    studies=[]
    if a.manifest:
        if not a.weights:
            p.error("--weights required for real evaluation")
        if a.validation_split:
            from validation_error_analysis import validation_rows
            rows = validation_rows(a.manifest, a.validation_split)
        else:
            with open(a.manifest) as f:
                rows = list(csv.DictReader(f))
        from nodules.dicom_io import read_ct
        from nodules.lidc import read_annotations
        from nodules.detector import predict
        for row in rows:
            vol,s,z,uid=read_ct(row["dicom_dir"],row.get("series_uid") or None)
            refs=read_annotations(row["xml_path"],z,s,series_uid=uid)
            preds=predict(vol,a.weights,confidence=.05,device=a.device,input_mode=a.input_mode,imgsz=a.imgsz)
            studies.append((group_boxes(preds,s),group_boxes(refs,s,min_slices=1)))
        kind="validation only (frozen split verified)" if a.validation_split else "held-out manifest (caller responsible for split)"
    else:
        _,s,refs,preds=synthetic_study()
        studies=[(group_boxes(preds,s),group_boxes(refs,s,min_slices=1))]
        kind="synthetic scripted detections; NOT model performance"
    report = {"mode":kind,"input_mode":a.input_mode,"metrics":evaluate_studies(studies)}
    if a.manifest:
        report.update(imgsz=a.imgsz, scans=len(studies))
    if a.validation_split:
        from validation_error_analysis import summarize, THRESHOLDS
        report["size_strata"] = {str(t): summarize(studies, t)[0] for t in THRESHOLDS}
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main()
