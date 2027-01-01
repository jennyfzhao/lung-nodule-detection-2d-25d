import pytest
from compare_v24 import validation_partitions, report_studies
from nodules.core import Finding


def test_validation_partitions_exclude_both_tests():
    old = {"a":"train", "b":"val", "c":"test"}
    new = {"a":"train", "b":"val", "d":"train", "e":"val", "f":"test"}
    assert validation_partitions(old,new) == {"original_validation":{"b"}, "fresh_validation":{"e"}, "combined_validation":{"b","e"}}
    with pytest.raises(ValueError, match="test overlaps"):
        validation_partitions(old, dict(new,c="train"))
    with pytest.raises(ValueError, match="membership changed"):
        validation_partitions(old,dict(new,b="train"))


def test_report_studies():
    finding = Finding([], 8, 0, .9, "nodule", (0,0,0))
    r = report_studies([([finding],[finding]), ([],[finding])])
    assert r["scans"] == 2 and r["reference_lesions"] == 2
    assert r["operating_points"][0]["sensitivity"] == .5
    assert r["size_strata"]["0.1"]["6–<10 mm"]["matched"] == 1
