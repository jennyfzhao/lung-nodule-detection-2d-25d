"""Validate 2.5D dataset identity and channel order against the frozen 2D dataset."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image


def verify(source, context):
    source, context = Path(source), Path(context)
    if json.loads((source/"split.json").read_text()) != json.loads((context/"split.json").read_text()):
        raise ValueError("Patient split mismatch")
    counts={}
    for part in ("train","val","test"):
        original=source/"images"/part
        transformed=context/"images"/part
        names={p.name for p in original.glob("*.png")}
        labels={Path(n).with_suffix(".txt").name for n in names}
        if not names or names != {p.name for p in transformed.glob("*.png")}:
            raise ValueError(f"{part}: image names mismatch")
        for root in (source, context):
            if labels != {p.name for p in (root/"labels"/part).glob("*.txt")}:
                raise ValueError(f"{part}: image-label alignment mismatch")
        for name in labels:
            if (source/"labels"/part/name).read_bytes() != (context/"labels"/part/name).read_bytes():
                raise ValueError(f"{part}: label content mismatch")
        # Test partition is checked for identity, not inspected for image content.
        if part != "test":
            studies=defaultdict(list)
            for name in names:
                m=re.fullmatch(r"(study\d+)_(\d+)\.png",name)
                if m is None:
                    raise ValueError(f"{part}: unexpected axial filename")
                studies[m[1]].append((int(m[2]),name))
            for seq in studies.values():
                seq.sort()
                if [i for i,_ in seq]!=list(range(len(seq))):
                    raise ValueError(f"{part}: noncontiguous slice sequence")
                originals=[]
                for _,name in seq:
                    with Image.open(original/name) as im:
                        rgb=np.asarray(im.convert("RGB"))
                    if not (np.array_equal(rgb[...,0],rgb[...,1]) and np.array_equal(rgb[...,1],rgb[...,2])):
                        raise ValueError("Expected grayscale baseline")
                    originals.append(rgb[...,0].copy())
                for i,(_,name) in enumerate(seq):
                    with Image.open(transformed/name) as im:
                        rgb=np.asarray(im.convert("RGB"))
                    expected=np.stack([originals[max(i-1,0)],originals[i],originals[min(i+1,len(seq)-1)]],axis=-1)
                    if not np.array_equal(rgb,expected):
                        raise ValueError(f"{part}: context channel mismatch: {name}")
        counts[part]=len(names)
    return counts


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source")
    p.add_argument("context")
    a=p.parse_args()
    print(json.dumps({"verified":verify(a.source,a.context),"test_pixels_inspected":False},indent=2))
