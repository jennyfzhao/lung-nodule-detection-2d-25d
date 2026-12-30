"""Build YOLO dataset from a manifest of de-identified LIDC studies."""
import argparse,csv,json
from pathlib import Path
from PIL import Image
from nodules.core import patient_split,slice_rgb,yolo_label
from nodules.dicom_io import read_ct
from nodules.lidc import read_annotations,CLASSES

def main():
    p=argparse.ArgumentParser()
    p.add_argument("manifest",help="CSV: patient_id,dicom_dir,xml_path,series_uid")
    p.add_argument("output")
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--split-file",help="Frozen JSON mapping patient IDs to train/val/test")
    p.add_argument("--input-mode",choices=["2d","2.5d"],default="2d")
    a=p.parse_args()
    rows=list(csv.DictReader(open(a.manifest)))
    patient_ids={r["patient_id"] for r in rows}
    splits=json.loads(Path(a.split_file).read_text()) if a.split_file else patient_split(patient_ids,a.seed)
    if set(splits)!=patient_ids or set(splits.values())!={"train","val","test"}:
        p.error("Split must match the manifest patients exactly and contain train, val, and test")
    root=Path(a.output).resolve()
    root.mkdir(parents=True,exist_ok=False)
    for split in ("train","val","test"):
        for sub in ("images","labels"):
            (root/sub/split).mkdir(parents=True,exist_ok=True)
    for i,row in enumerate(rows):
        split=splits[row["patient_id"]]
        vol,spacing,z,uid=read_ct(row["dicom_dir"],row.get("series_uid") or None)
        boxes=read_annotations(row["xml_path"],z,spacing,series_uid=uid)
        for zi,slice_hu in enumerate(vol):
            name=f"study{i:05d}_{zi:04d}"
            Image.fromarray(slice_rgb(vol,zi,a.input_mode)).save(root/"images"/split/(name+".png"))
            h,w=slice_hu.shape
            labels=[yolo_label(b,w,h,CLASSES) for b in boxes if b.z==zi]
            (root/"labels"/split/(name+".txt")).write_text("\n".join(labels))
    (root/"data.yaml").write_text(f'path: {json.dumps(str(root))}\ntrain: images/train\nval: images/val\ntest: images/test\nnames: ["nodule"]\n')
    (root/"split.json").write_text(json.dumps(splits,indent=2))
if __name__=="__main__":
    main()
