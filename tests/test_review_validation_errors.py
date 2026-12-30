import numpy as np
from review_validation_errors import center_voxel, make_sheet


def test_physical_center_and_sheet():
    assert center_voxel((4.,10.,12.),(2.,.5,.5))==(2.,20.,24.)
    vol=np.zeros((3,32,32),dtype=float)
    sheet=make_sheet(vol,(2.,.5,.5),[],{"center_mm":[0.,5.,5.],
        "type":"unmatched_prediction","diameter_mm":4.},"error_01")
    assert sheet.size==(1224,364)
