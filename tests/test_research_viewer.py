from pathlib import Path
import numpy as np
from nodules.core import Box, group_boxes
from nodules.research_viewer import draw_slice, get_cases
import pytest
import json


def test_overlay_is_optional():
    v=np.zeros((2,32,32),dtype=np.float32)
    boxes=[Box(0,5,5,12,12,.9),Box(1,5,5,12,12,.9)]
    findings=group_boxes(boxes,(1.,1.,1.))
    raw=draw_slice(v,0,findings,boxes,False,False)
    pred=draw_slice(v,0,findings,boxes,True,False)
    ref=draw_slice(v,0,findings,boxes,False,True)
    assert raw.getpixel((5,5))!=(255,179,71)
    assert pred.getpixel((5,5))==(255,179,71)
    assert ref.getpixel((5,5))==(82,227,176)


def test_viewer_rejects_test_series(tmp_path):
    (tmp_path/"data/expanded_cohort").mkdir(parents=True)
    (tmp_path/"experiments/cohorts").mkdir(parents=True)
    (tmp_path/"experiments/cohorts/expanded_split.json").write_text(json.dumps({"a":"val","b":"test"}))
    manifest=tmp_path/"data/expanded_cohort/val.csv"
    manifest.write_text("patient_id\na\n")
    assert get_cases(tmp_path)[0]["patient_id"]=="a"
    manifest.write_text("patient_id\nb\n")
    with pytest.raises(ValueError):
        get_cases(tmp_path)
