import json
from types import SimpleNamespace
import pytest
from final_holdout_v2 import build_selection, evaluate, file_hashes


def test_frozen_selection_checks_hashes_and_manifest(tmp_path):
    old = {"train":"train", "oldtest":"test", **{f"old{i}":"val" for i in range(8)}}
    new = {k:v for k,v in old.items() if v != "test"} | {f"fresh{i}":"val" for i in range(15)} | {f"test{i}":"test" for i in range(25)}
    def put(name, value):
        p = tmp_path/name; p.write_text(value); return p
    a = SimpleNamespace(old_split=put("old.json",json.dumps(old)), new_split=put("new.json",json.dumps(new)), manifest=put("test.csv","patient_id\n"+"\n".join(f"test{i}" for i in range(25))+"\n"), v1_weights=put("v1.pt","one"), v24_weights=put("v24.pt","two"))
    hashes = file_hashes({"v1":a.v1_weights,"v24":a.v24_weights,"old":a.old_split,"new":a.new_split})
    records = {k:{"scans":n,"operating_points":[{"threshold":.1}]} for k,n in [("original_validation",8),("fresh_validation",15),("combined_validation",23)]}
    a.validation = put("validation.json",json.dumps({"partition":"validation only","input_mode":"2.5d","imgsz":640,"inference_confidence_floor":.05,"match_tolerance_mm":5,"checkpoint_sha256":{k:hashes[k] for k in ("v1","v24")},"split_sha256":{"v1":hashes["old"],"v24":hashes["new"]},"models":{"v1":records,"v24":records}}))
    selection = build_selection(a)
    assert selection["test_scans"] == 25 and selection["selected_model"] == "v24"
    a.confirm_locked_test = False
    with pytest.raises(ValueError, match="confirm-locked-test"):
        evaluate(a)
    a.v24_weights.write_text("changed")
    with pytest.raises(ValueError, match="fingerprint"):
        build_selection(a)
