import pytest
from freeze_v2 import freeze


def test_v2_freeze_keeps_old_validation_and_excludes_old_test():
    old = [{"patient_id": p, "series_uid": p} for p in ("tr", "va", "te")]
    split = {"tr": "train", "va": "val", "te": "test"}
    new = [{"patient_id": f"new{i}", "series_uid": f"new{i}"} for i in range(24)]
    qc = [dict(r, status="pass") for r in new]
    rows, result = freeze(old, split, new, qc, {"prior-rejected"}, test_count=2, val_count=2)
    assert result["tr"] == "train" and result["va"] == "val" and "te" not in result
    assert list(result.values()).count("test") == 2
    assert list(result.values()).count("val") == 3
    assert list(result.values()).count("train") == 21
    assert {r["patient_id"] for r in rows} == set(result)
    assert freeze(old, split, new, qc, {"prior-rejected"}, test_count=2, val_count=2) == (rows, result)
    with pytest.raises(ValueError, match="overlaps"):
        freeze(old, split, new, qc, {"new0"}, test_count=2, val_count=2)
    with pytest.raises(ValueError, match="Insufficient"):
        freeze(old, split, new, qc, set(), test_count=3, val_count=2)
