"""Read single-frame axial CT, preserving physical geometry; fail on ambiguity."""
from pathlib import Path
from collections import defaultdict
import numpy as np


def read_ct(directory, series_uid=None):
    import pydicom
    from pydicom.errors import InvalidDicomError
    groups=defaultdict(list)
    for path in Path(directory).rglob("*"):
        if not path.is_file():
            continue
        try:
            ds=pydicom.dcmread(path)
        except (InvalidDicomError, OSError):
            continue
        if ds.get("Modality")!="CT" or "PixelData" not in ds:
            continue
        if "LOCALIZER" in [str(v).upper() for v in ds.get("ImageType",[])]:
            continue
        if int(ds.get("NumberOfFrames",1))!=1:
            continue
        groups[str(ds.SeriesInstanceUID)].append(ds)
    if not groups:
        raise ValueError("No usable single-frame CT series")
    if series_uid is None:
        if len(groups)!=1:
            raise ValueError("Multiple CT series; specify series_uid explicitly")
        series_uid=next(iter(groups))
    series=groups[series_uid]
    if len(series)<2:
        raise ValueError("At least two slices required")
    ori=np.array(series[0].ImageOrientationPatient,float)
    normal=np.cross(ori[:3],ori[3:])
    # LIDC XML records axial z values; reject oblique/tilted acquisition.
    if not np.allclose(normal,[0,0,1],atol=1e-3):
        raise ValueError("Only standard axial orientation supported")
    series.sort(key=lambda d: float(d.ImagePositionPatient[2]))
    positions=np.array([d.ImagePositionPatient for d in series],float)
    delta=np.diff(positions[:,2])
    if np.any(delta<=0) or not np.allclose(delta,np.median(delta),atol=.1,rtol=.02):
        raise ValueError("Duplicate or irregular slice positions")
    if not np.allclose(positions[:,:2],positions[0,:2],atol=.1):
        raise ValueError("Nonuniform in-plane origin")
    sy,sx=map(float,series[0].PixelSpacing)
    slices=[]
    for ds in series:
        if not np.allclose(ds.ImageOrientationPatient,ori,atol=1e-3) or not np.allclose(ds.PixelSpacing,[sy,sx]):
            raise ValueError("Inconsistent slice geometry")
        slices.append(ds.pixel_array.astype(np.float32)*float(ds.get("RescaleSlope",1))+float(ds.get("RescaleIntercept",0)))
    return np.stack(slices), (float(np.median(delta)),sy,sx), positions[:,2],series_uid
