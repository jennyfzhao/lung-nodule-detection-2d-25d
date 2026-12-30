import json
from types import SimpleNamespace
import pytest
from final_holdout import exact_test_rows, freeze, verified_selection


def test_test_partition_guard(tmp_path):
    split=tmp_path/"split.json"
    split.write_text(json.dumps({"a":"test","b":"val"}))
    manifest=tmp_path/"manifest.csv"
    manifest.write_text("patient_id\na\n")
    assert exact_test_rows(manifest,split)[0]["patient_id"]=="a"
    manifest.write_text("patient_id\nb\n")
    with pytest.raises(ValueError):
        exact_test_rows(manifest,split)


def test_freeze_and_hash_guard(tmp_path):
    weights=tmp_path/"expanded_25d/weights/best.pt"
    weights.parent.mkdir(parents=True)
    weights.write_bytes(b"synthetic test weights")
    split=tmp_path/"split.json"
    split.write_text("{}")
    validation=tmp_path/"val.json"
    validation.write_text(json.dumps({"partition":"validation only","models":{"context":{
        "operating_points":[{"threshold":.1,"tp":10,"fp":10,"fn":3}]}}}))
    args=SimpleNamespace(validation=validation,model="context",threshold=.1,
                         run_root=tmp_path,split_file=split,selection=tmp_path/"selection.json",
                         rationale="Synthetic test")
    freeze(args)
    selection,actual=verified_selection(args)
    assert actual==weights and selection["confidence_threshold"]==.1
    with pytest.raises(FileExistsError):
        freeze(args)
    weights.write_bytes(b"changed weights")
    with pytest.raises(ValueError):
        verified_selection(args)
