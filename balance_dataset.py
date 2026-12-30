"""Build a deterministic training-only resampling experiment; preserve held-out datasets."""
import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import shutil


def sample_training(positive, negative, fraction=.25, seed=42):
    """Keep the original training set size; fairly replicate positives and sample negatives."""
    positive, negative = sorted(positive), sorted(negative)
    if not (0 < fraction < 1) or not positive or not negative:
        raise ValueError("Need positive and negative slices and a target between zero and one")
    if len(set(positive+negative)) != len(positive)+len(negative):
        raise ValueError("Duplicate source slice IDs")
    n = len(positive)+len(negative)
    wanted = round(n*fraction)
    if wanted < len(positive) or n-wanted > len(negative) or wanted >= n:
        raise ValueError("Target must increase the positive fraction while keeping all positive sources")
    rng = random.Random(seed)
    repeats, remainder = divmod(wanted,len(positive))
    selected = positive*repeats + rng.sample(positive,remainder)
    selected += rng.sample(negative,n-wanted)
    rng.shuffle(selected)
    return selected


def pairs(root, split):
    ims={p.stem:p for p in (root/"images"/split).glob("*.png")}
    lbs={p.stem:p for p in (root/"labels"/split).glob("*.txt")}
    if not ims or set(ims)!=set(lbs):
        raise ValueError(f"Missing or unmatched {split} image/label pairs")
    return {k:(ims[k],lbs[k]) for k in sorted(ims)}


def link_or_copy(src,dst):
    try:
        os.link(src,dst)
    except OSError:
        shutil.copyfile(src,dst)


def build(source, destination, fraction=.25, seed=42):
    source,destination=Path(source).resolve(),Path(destination).resolve()
    train=pairs(source,"train")
    positive=[k for k,(_,l) in train.items() if l.read_text().strip()]
    positive_set=set(positive)
    negative=[k for k in train if k not in positive_set]
    selected=sample_training(positive,negative,fraction,seed)
    val,test=pairs(source,"val"),pairs(source,"test")
    split=(source/"split.json").read_text()
    destination.mkdir(parents=True,exist_ok=False)
    for part in ("train","val","test"):
        for sub in ("images","labels"):
            (destination/sub/part).mkdir(parents=True)
    rows=[]
    for i,k in enumerate(selected):
        img,label=train[k]
        name=f"sample{i:06d}"
        link_or_copy(img,destination/"images/train"/(name+".png"))
        link_or_copy(label,destination/"labels/train"/(name+".txt"))
        rows.append({"sample":name,"source_slice":k,"reference_positive":int(k in positive_set)})
    for part,data in (("val",val),("test",test)):
        for k,(img,label) in data.items():
            link_or_copy(img,destination/"images"/part/img.name)
            link_or_copy(label,destination/"labels"/part/label.name)
    manifest=destination/"sampling_manifest.csv"
    with manifest.open("x",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader();w.writerows(rows)
    (destination/"split.json").write_text(split)
    (destination/"data.yaml").write_text(f'path: {json.dumps(str(destination))}\ntrain: images/train\nval: images/val\ntest: images/test\nnames: ["nodule"]\n')
    selected_positive=sum(r["reference_positive"] for r in rows)
    summary=dict(seed=seed,target_fraction=fraction,source_train_images=len(train),
                 source_positive=len(positive),source_negative=len(negative),
                 sampled_train_images=len(rows),sampled_positive=selected_positive,
                 sampled_negative=len(rows)-selected_positive,unique_train_sources=len(set(selected)),
                 validation_images=len(val),test_images=len(test),
                 sampling_manifest_sha256=sha256(manifest.read_bytes()).hexdigest(),
                 note="Training-only resampling; frozen validation and test pairs unchanged. Treat linked files as read-only.")
    (destination/"sampling_summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source");p.add_argument("destination")
    p.add_argument("--positive-fraction",type=float,default=.25)
    p.add_argument("--seed",type=int,default=42)
    a=p.parse_args()
    print(json.dumps(build(a.source,a.destination,a.positive_fraction,a.seed),indent=2))


if __name__=="__main__":
    main()
