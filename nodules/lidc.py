"""Convert LIDC-IDRI XML contours to native, consensus slice boxes."""
import xml.etree.ElementTree as ET
import numpy as np
from .core import Box,iou

CLASSES=["nodule"]

def read_annotations(xml_path,z_positions,spacing,min_diameter_mm=3.,min_readers=2,series_uid=None):
    root=ET.parse(xml_path).getroot()
    for node in root.iter():
        node.tag=node.tag.split("}")[-1]
    if series_uid is not None and root.findtext(".//SeriesInstanceUid") != series_uid:
        raise ValueError("XML series UID does not match CT series")
    sz,sy,sx=spacing
    groups=[]
    for rid,session in enumerate(root.findall(".//readingSession")):
        for lesion in session.findall("unblindedReadNodule"):
            contours=[]
            for roi in lesion.findall("roi"):
                if roi.findtext("inclusion","TRUE").upper()!="TRUE":
                    continue
                z=float(roi.findtext("imageZposition"))
                zi=int(np.argmin(abs(z_positions-z)))
                if abs(z_positions[zi]-z)>sz/2:
                    raise ValueError("Annotation outside CT volume")
                pts=[(int(p.findtext("xCoord")),int(p.findtext("yCoord"))) for p in roi.findall("edgeMap")]
                if len(pts)<3:
                    continue
                xs,ys=zip(*pts)
                if max(xs)>min(xs) and max(ys)>min(ys):
                    contours.append(Box(zi,min(xs),min(ys),max(xs)+1,max(ys)+1))
            if not contours or max(max((b.x2-b.x1)*sx,(b.y2-b.y1)*sy) for b in contours)<min_diameter_mm:
                continue
            # Require overlap of contours on at least one common slice.
            candidates=[(max((iou(a,b) for a in contours for b in old),default=0),i)
                        for i,g in enumerate(groups) if rid not in {r for r,_ in g}
                        for old in [[b for _,bs in g for b in bs]]]
            if candidates and max(candidates)[0]>=.2:
                groups[max(candidates)[1]].append((rid,contours))
            else:
                groups.append([(rid,contours)])
    output=[]
    for group in groups:
        if len(group)<min_readers:
            continue
        for zi in sorted({b.z for _,bs in group for b in bs}):
            bs=[b for _,boxes in group for b in boxes if b.z==zi]
            output.append(Box(zi,*map(float,np.median([[b.x1,b.y1,b.x2,b.y2] for b in bs],axis=0))))
    return output
