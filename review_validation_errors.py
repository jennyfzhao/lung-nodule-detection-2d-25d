"""Local-only validation error contact sheets from previously grouped candidate centers.

Reference boxes are reader-consensus slice annotations; crosses are grouped centers,
not detector boxes or segmentations. All output belongs under ignored data/.
"""
import argparse
import csv
import html
import json
from collections import defaultdict
from pathlib import Path
from PIL import Image, ImageDraw

from nodules.core import window_hu
from nodules.dicom_io import read_ct
from nodules.lidc import read_annotations
from validation_error_analysis import validation_rows


def center_voxel(center_mm, spacing):
    return tuple(float(v) / float(s) for v, s in zip(center_mm, spacing))


def panel(vol, zi, cx, cy, bounds, refs, target, label, size=300):
    x0, y0, x1, y1 = bounds
    img = Image.fromarray(window_hu(vol[zi])).convert("RGB")
    img = img.crop(bounds).resize((size, size))
    draw = ImageDraw.Draw(img)
    sx, sy = size / (x1 - x0), size / (y1 - y0)
    for b in refs:
        if b.z != zi:
            continue
        points = ((b.x1-x0)*sx, (b.y1-y0)*sy,
                  (b.x2-x0)*sx, (b.y2-y0)*sy)
        if points[2] < 0 or points[3] < 0 or points[0] >= size or points[1] >= size:
            continue
        draw.rectangle(points, outline="#55ff88", width=2)
    x, y = (cx-x0)*sx, (cy-y0)*sy
    r = 7
    draw.line((x-r,y,x+r,y), fill=target, width=2)
    draw.line((x,y-r,x,y+r), fill=target, width=2)
    draw.rectangle((0,0,size,19), fill="#101820")
    draw.text((5,3),label,fill="white")
    return img


def make_sheet(vol, spacing, refs, error, name):
    z, y, x = center_voxel(error["center_mm"], spacing)
    zi = min(max(round(z),0),len(vol)-1)
    h,w = vol.shape[1:]
    # A fixed 50-mm physical field of view, with padding if near the image edge.
    half_x, half_y = max(1,round(25/spacing[2])), max(1,round(25/spacing[1]))
    crop = (round(x)-half_x,round(y)-half_y,round(x)+half_x,round(y)+half_y)
    color = "#ffbe42" if error["type"]=="unmatched_prediction" else "#ff6262"
    sheet = Image.new("RGB",(1224,364),"#101820")
    draw = ImageDraw.Draw(sheet)
    draw.text((12,9),f"{name} | {error['type'].replace('_',' ')} | approximate diameter {error['diameter_mm']:.1f} mm",fill="white")
    items = [(zi,(0,0,w,h),f"Full axial | slice {zi}")]
    for delta, label in [(-1,"Previous"),(0,"Center"),(1,"Next")]:
        z2=min(max(zi+delta,0),len(vol)-1)
        items.append((z2,crop,f"{label} | slice {z2}"))
    for i,(z2,bounds,label) in enumerate(items):
        sheet.paste(panel(vol,z2,x,y,bounds,refs,color,label),(6+i*306,30))
    draw.text((12,341),"Green: reference slice boxes | cross: grouped center (projected across adjacent slices) | research only",fill="white")
    return sheet


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest",default="data/expanded_cohort/val.csv")
    p.add_argument("--split-file",default="experiments/cohorts/expanded_split.json")
    p.add_argument("--review",default="data/paired_validation_review.json")
    p.add_argument("--output",default="data/validation_review_25d")
    p.add_argument("--model",choices=["baseline","context"],default="context")
    p.add_argument("--threshold",default="0.1")
    a=p.parse_args()
    rows=validation_rows(a.manifest,a.split_file)
    raw=json.loads(Path(a.review).read_text())
    if raw["scan_index_order"] != [r["patient_id"] for r in rows]:
        raise ValueError("Private review scan order does not match manifest")
    records=raw["errors"][a.model][str(float(a.threshold))]
    out=Path(a.output).resolve()
    if "data" not in out.parts:
        raise ValueError("Private review destination must be under a data/ directory")
    out.mkdir(parents=True,exist_ok=False)
    by_scan=defaultdict(list)
    for i,e in enumerate(records,1):
        by_scan[e["scan_index"]].append((i,e))
    entries={}
    for idx,errors in by_scan.items():
        row=rows[idx]
        vol,spacing,z,uid=read_ct(row["dicom_dir"],row.get("series_uid") or None)
        refs=read_annotations(row["xml_path"],z,spacing,series_uid=uid)
        for i,e in errors:
            name=f"error_{i:02d}"
            make_sheet(vol,spacing,refs,e,name).save(out/f"{name}.png")
            entries[i]={"case":name,"error_type":e["type"],
                        "approximate_diameter_mm":round(e["diameter_mm"],2),
                        "confidence":round(e["confidence"],4) if "confidence" in e else "",
                        "review_category":"","notes":""}
    fields=["case","error_type","approximate_diameter_mm","confidence","review_category","notes"]
    with (out/"review.csv").open("w") as f:
        writer=csv.DictWriter(f,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        writer.writerows(entries[i] for i in sorted(entries))
    page=['<!doctype html><html><meta charset="utf-8"><title>Validation error review</title>',
          '<style>body{font:16px system-ui;background:#f5f7fa;color:#18212b;margin:32px auto;max-width:1300px;padding:0 20px}article{background:white;padding:16px;margin:14px 0;border-radius:9px}img{width:100%;height:auto}a{color:#095b9e}</style>',
          '<h1>Validation error review — research only</h1>',
          '<p>Use the full axial slice and neighboring crops. Green boxes are consensus annotations. The cross is a grouped center, not an exact detection box. Do not infer malignancy or clinical diagnosis. Record observations in <a href="review.csv">review.csv</a>.</p>',
          '<p>Suggested exploratory categories: possible vascular structure, pleural-adjacent, other structure, annotation/centroid mismatch, low contrast, indeterminate. These labels are not adjudicated clinical truth.</p>']
    for i in sorted(entries):
        row=entries[i]; name=row["case"]
        page.append(f'<article><h2>{html.escape(name)} — {html.escape(row["error_type"].replace("_"," "))}</h2><img src="{name}.png" alt="Local validation contact sheet"></article>')
    page.append('</html>')
    (out/"index.html").write_text("\n".join(page))
    print(f"Created {len(entries)} private error sheets in {out}")


if __name__=="__main__":
    main()
