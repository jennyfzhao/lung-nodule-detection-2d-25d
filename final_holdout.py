"""Freeze a validation-selected detector/threshold, then evaluate the test split once.

No model selection on test data. Aggregate research metrics only.
"""
import argparse
import csv
import json
from pathlib import Path

from archive_run import sha256
from validation_error_analysis import MODELS


def exact_test_rows(manifest, split_file):
    split=json.loads(Path(split_file).read_text())
    expected={p for p,v in split.items() if v=="test"}
    with Path(manifest).open() as f:
        rows=list(csv.DictReader(f))
    actual=[r["patient_id"] for r in rows]
    if not expected or len(actual)!=len(set(actual)) or set(actual)!=expected:
        raise ValueError("Manifest must contain exactly the frozen test patients once each")
    return rows


def write_new(path, obj):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("x") as f:
        json.dump(obj,f,indent=2)
        f.write("\n")


def freeze(args):
    validation=json.loads(Path(args.validation).read_text())
    if validation["partition"]!="validation only":
        raise ValueError("Selection must use archived validation-only results")
    points=validation["models"][args.model]["operating_points"]
    point=next((r for r in points if r["threshold"]==args.threshold),None)
    if point is None:
        raise ValueError("Threshold must be one of the recorded validation points")
    run,mode=MODELS[args.model]
    weights=Path(args.run_root)/run/"weights/best.pt"
    selection={"research_only":True,"model":args.model,"input_mode":mode,
               "run":run,"checkpoint":"best.pt","checkpoint_sha256":sha256(weights),
               "split_sha256":sha256(Path(args.split_file)),
               "validation_sha256":sha256(Path(args.validation)),
               "confidence_threshold":args.threshold,"inference_confidence_floor":.05,
               "match_tolerance_mm":5.,"validation_operating_point":point,
               "selection_rationale":args.rationale}
    write_new(args.selection,selection)
    print(f"Frozen selection: {args.selection}. No test data was evaluated.")


def verified_selection(args):
    selection=json.loads(Path(args.selection).read_text())
    run,mode=MODELS[selection["model"]]
    if (selection["run"],selection["input_mode"],selection["checkpoint"])!=(run,mode,"best.pt"):
        raise ValueError("Unexpected selection configuration")
    weights=Path(args.run_root)/run/"weights/best.pt"
    for path,key in [(weights,"checkpoint_sha256"),(Path(args.split_file),"split_sha256"),
                     (Path(args.validation),"validation_sha256")]:
        if sha256(path)!=selection[key]:
            raise ValueError(f"Frozen artifact changed: {key}")
    recorded=json.loads(Path(args.validation).read_text())
    point=next((x for x in recorded["models"][selection["model"]]["operating_points"]
                if x["threshold"]==selection["confidence_threshold"]),None)
    if point is None or point!=selection["validation_operating_point"]:
        raise ValueError("Selection threshold/validation point does not match archived validation")
    if selection["inference_confidence_floor"]!=.05 or selection["match_tolerance_mm"]!=5.:
        raise ValueError("Unexpected frozen evaluation settings")
    return selection,weights


def evaluate(args):
    if not args.confirm_locked_test:
        raise ValueError("Use --confirm-locked-test only after final selection is frozen")
    if Path(args.output).exists():
        raise FileExistsError("Test result already exists; preserve it and do not tune on it")
    selection,weights=verified_selection(args)
    rows=exact_test_rows(args.manifest,args.split_file)
    from nodules.core import evaluate_studies,group_boxes
    from nodules.dicom_io import read_ct
    from nodules.lidc import read_annotations
    from nodules.detector import predict
    studies=[]
    for i,row in enumerate(rows,1):
        print(f"Independent test scan {i}/{len(rows)}",flush=True)
        vol,spacing,z,uid=read_ct(row["dicom_dir"],row.get("series_uid") or None)
        refs=read_annotations(row["xml_path"],z,spacing,series_uid=uid)
        preds=predict(vol,weights,confidence=selection["inference_confidence_floor"],
                      device=args.device,input_mode=selection["input_mode"])
        studies.append((group_boxes(preds,spacing),group_boxes(refs,spacing,min_slices=1)))
    metrics=evaluate_studies(studies,thresholds=(selection["confidence_threshold"],),
                             tolerance_mm=selection["match_tolerance_mm"])[0]
    result={"partition":"independent test","research_only":True,"scans":len(rows),
            "reference_lesions":sum(len(refs) for _,refs in studies),
            "selection_sha256":sha256(Path(args.selection)),
            "selection":selection,"matching":"grouped one-to-one center distance <=5 mm",
            "metrics":metrics}
    write_new(args.output,result)
    print(json.dumps(result,indent=2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--selection",default="experiments/final-selection.json")
    p.add_argument("--validation",default="experiments/expansion-006-context/paired_validation_errors.json")
    p.add_argument("--split-file",default="experiments/cohorts/expanded_split.json")
    p.add_argument("--run-root",default="runs/detect/runs")
    cmds=p.add_subparsers(dest="command",required=True)
    f=cmds.add_parser("freeze")
    f.add_argument("--model",choices=list(MODELS),required=True)
    f.add_argument("--threshold",type=float,required=True)
    f.add_argument("--rationale",required=True)
    e=cmds.add_parser("evaluate")
    e.add_argument("--manifest",default="data/expanded_cohort/test.csv")
    e.add_argument("--device",default="mps")
    e.add_argument("--output",default="data/final_test_results.json")
    e.add_argument("--confirm-locked-test",action="store_true")
    args=p.parse_args()
    if args.command=="freeze":
        freeze(args)
    else:
        evaluate(args)


if __name__=="__main__":
    main()
