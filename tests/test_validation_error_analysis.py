import json
import pytest
from nodules.core import Finding, evaluate_studies
from validation_error_analysis import match, summarize, validation_rows


def finding(x, diameter, confidence=1.):
    return Finding([], diameter, 0., confidence, "nodule", (0., 0., x))


def test_partition_guard(tmp_path):
    split = tmp_path / "split.json"
    split.write_text(json.dumps({"a": "val", "b": "test"}))
    manifest = tmp_path / "manifest.csv"
    manifest.write_text("patient_id\na\n")
    assert validation_rows(manifest, split)[0]["patient_id"] == "a"
    manifest.write_text("patient_id\na\nb\n")
    with pytest.raises(ValueError):
        validation_rows(manifest, split)


def test_matching_and_size_strata():
    refs = [finding(0, 4), finding(20, 8), finding(40, 12)]
    preds = [finding(1, 4, .8), finding(2, 4, .7), finding(20, 8, .09)]
    studies = [(preds, refs)]
    matched, fps, missed = match(preds, refs, .1)
    assert len(matched) == len(fps) == 1
    assert missed == [1, 2]
    sizes, review = summarize(studies, .1)
    assert sizes["<6 mm"]["matched"] == 1
    assert sizes["6–<10 mm"]["missed"] == 1
    assert sizes[">=10 mm"]["missed"] == 1
    point = evaluate_studies(studies, thresholds=(.1,))[0]
    assert point["tp"] == 1 and point["fn"] == 2 and point["fp"] == 1
    assert len(review) == 3
