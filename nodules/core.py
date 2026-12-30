"""Research utilities. All coordinates are in native axial voxel space (z,y,x)."""
from dataclasses import dataclass
from collections import Counter
import math
import numpy as np


@dataclass(frozen=True)
class Box:
    z: int
    x1: float
    y1: float
    x2: float
    y2: float
    score: float = 1.0
    label: str = "nodule"

    def __post_init__(self):
        if self.z < 0 or not all(math.isfinite(v) for v in
                (self.x1, self.y1, self.x2, self.y2, self.score)):
            raise ValueError("Invalid box")
        if self.x2 <= self.x1 or self.y2 <= self.y1 or not 0 <= self.score <= 1:
            raise ValueError("Invalid box dimensions or confidence")

    @property
    def center(self):
        return ((self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2)


@dataclass
class Finding:
    boxes: list
    diameter_mm: float
    volume_mm3: float
    confidence: float
    label: str
    center_mm: tuple


def window_hu(volume, low=-1000., high=400.):
    if high <= low:
        raise ValueError("Invalid window")
    return np.round(np.clip((np.asarray(volume, dtype=np.float32)-low) /
                            (high-low), 0, 1)*255).astype(np.uint8)


def slice_rgb(volume, z, input_mode="2d"):
    """Encode a center axial slice as RGB, or its previous/center/next neighbors.

    Boundary slices repeat the nearest slice; no neighboring study is accessed.
    Channels retain native axial spacing; boxes refer only to the center slice.
    """
    if not 0 <= z < len(volume):
        raise IndexError("Slice index outside volume")
    if input_mode == "2d":
        return np.repeat(window_hu(volume[z])[..., None], 3, axis=-1)
    if input_mode == "2.5d":
        indices = (max(0, z-1), z, min(len(volume)-1, z+1))
        return np.stack([window_hu(volume[i]) for i in indices], axis=-1)
    raise ValueError(f"Unknown input mode: {input_mode}")


def slice_bgr(volume, z, input_mode="2d"):
    """Ultralytics ndarray input is BGR, unlike the RGB training PNG."""
    return np.ascontiguousarray(slice_rgb(volume, z, input_mode)[..., ::-1])


def group_boxes(boxes, spacing, max_gap_mm=3., max_distance_mm=6.,
                min_slices=2, singleton_score=.8):
    """Greedy one-to-one linking between slices, using native physical spacing.

    Conservative baseline, not a segmentation or measured malignancy score.
    """
    sz, sy, sx = map(float, spacing)
    if min(sz, sy, sx) <= 0:
        raise ValueError("Spacing must be positive")
    groups = []
    for box in sorted(boxes, key=lambda b: (b.z, -b.score)):
        x, y = box.center
        eligible = []
        for i, track in enumerate(groups):
            last = track[-1]
            dz = (box.z - last.z)*sz
            lx, ly = last.center
            dist = math.hypot((x-lx)*sx, (y-ly)*sy)
            if 0 < dz <= max_gap_mm and dist <= max_distance_mm:
                eligible.append((dist, i))
        if eligible:
            groups[min(eligible)[1]].append(box)
        else:
            groups.append([box])
    findings = []
    for track in groups:
        if len(track) < min_slices and max(b.score for b in track) < singleton_score:
            continue
        widths = [(b.x2-b.x1)*sx for b in track]
        heights = [(b.y2-b.y1)*sy for b in track]
        depth = (track[-1].z-track[0].z+1)*sz
        # Approximate ellipsoid from largest in-plane box and extent.
        k = max(range(len(track)), key=lambda i: widths[i]*heights[i])
        cx, cy = np.mean([b.center for b in track], axis=0)
        cz = np.mean([b.z for b in track])
        findings.append(Finding(track, max(widths[k], heights[k]),
            math.pi/6*widths[k]*heights[k]*depth, max(b.score for b in track),
            Counter(b.label for b in track).most_common(1)[0][0],
            (float(cz*sz), float(cy*sy), float(cx*sx))))
    return sorted(findings, key=lambda f: -f.confidence)


def iou(a, b):
    if a.z != b.z:
        return 0.
    w = max(0., min(a.x2,b.x2)-max(a.x1,b.x1))
    h = max(0., min(a.y2,b.y2)-max(a.y1,b.y1))
    intersection = w*h
    return intersection / ((a.x2-a.x1)*(a.y2-a.y1) +
                           (b.x2-b.x1)*(b.y2-b.y1)-intersection)


def yolo_label(box, width, height, classes):
    x1,x2 = np.clip([box.x1,box.x2],0,width)
    y1,y2 = np.clip([box.y1,box.y2],0,height)
    if x2 <= x1 or y2 <= y1:
        raise ValueError("Box outside image")
    return f"{classes.index(box.label)} {(x1+x2)/2/width:.8f} {(y1+y2)/2/height:.8f} {(x2-x1)/width:.8f} {(y2-y1)/height:.8f}"


def evaluate_studies(studies, thresholds=(.1,.25,.5,.75), tolerance_mm=5.):
    """FROC points using one-to-one matching of candidate/target centers per scan.

    studies: iterable of (predicted Finding list, reference Finding list).
    A center-distance criterion is explicit; not the official LUNA16 protocol.
    """
    studies = list(studies)
    if not studies:
        raise ValueError("No studies")
    rows=[]
    for threshold in thresholds:
        tp=fp=fn=0
        for preds, refs in studies:
            unmatched=set(range(len(refs)))
            for p in sorted(preds,key=lambda x:-x.confidence):
                if p.confidence < threshold:
                    continue
                distances=[(math.dist(p.center_mm, refs[i].center_mm),i) for i in unmatched]
                if distances and min(distances)[0] <= tolerance_mm:
                    unmatched.remove(min(distances)[1]); tp+=1
                else:
                    fp+=1
            fn+=len(unmatched)
        rows.append(dict(threshold=threshold,tp=tp,fp=fp,fn=fn,
            sensitivity=tp/(tp+fn) if tp+fn else None,
            precision=tp/(tp+fp) if tp+fp else None,
            fp_per_scan=fp/len(studies)))
    return rows


def patient_split(patient_ids, seed=42):
    """Fixed patient-level split; all slices/series for one patient stay together."""
    ids=sorted(set(patient_ids))
    if len(ids)<3:
        raise ValueError("At least three patients required")
    rng=np.random.default_rng(seed)
    rng.shuffle(ids)
    n=max(1,round(.15*len(ids)))
    return {p: ("test" if i<n else "val" if i<2*n else "train")
            for i,p in enumerate(ids)}


def synthetic_study(seed=17):
    """Artificial phantom and scripted detections. No real CT or trained model."""
    rng=np.random.default_rng(seed)
    z,y,x=np.ogrid[:24,:128,:128]
    v=np.full((24,128,128),-1000.,dtype=np.float32)
    body=((x-64)/60)**2+((y-64)/52)**2<1
    v[:]=np.where(body,30,-1000)
    for cx in (39,89):
        lung=((x-cx)/23)**2+((y-64)/38)**2<1
        v[:]=np.where(lung,-780,v)
    v+=rng.normal(0,18,v.shape).astype(np.float32)
    refs=[]; preds=[]
    for cz,cy,cx,r in [(8,54,38,5),(16,72,88,4)]:
        mask=(x-cx)**2+(y-cy)**2+(z-cz)**2<=r*r
        v[mask]=-120
        for zi in range(cz-r+1,cz+r):
            radius=math.sqrt(r*r-(zi-cz)**2)
            b=Box(zi,cx-radius,cy-radius,cx+radius,cy+radius,1.)
            refs.append(b)
            if zi%3!=0:
                preds.append(Box(zi,b.x1+.3,b.y1,b.x2+.3,b.y2,.86))
    preds.append(Box(3,79,40,85,46,.82))
    return v,(1.,1.,1.),refs,preds
