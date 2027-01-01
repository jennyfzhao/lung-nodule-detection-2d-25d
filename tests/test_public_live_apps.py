from io import BytesIO
from pathlib import Path
import zipfile
import pytest
from streamlit.testing.v1 import AppTest
from nodules.live_upload import extract_ct_zip

ROOT=Path(__file__).resolve().parents[1]

def test_zip_paths_are_never_used(tmp_path):
    data=BytesIO()
    with zipfile.ZipFile(data,"w") as z:
        z.writestr("../not-a-dicom",b"test")
    extract_ct_zip(data.getvalue(),tmp_path)
    assert (tmp_path/"slice_0000").read_bytes()==b"test"
    assert not (tmp_path.parent/"not-a-dicom").exists()

def test_empty_zip_rejected(tmp_path):
    data=BytesIO()
    with zipfile.ZipFile(data,"w"):
        pass
    with pytest.raises(ValueError):
        extract_ct_zip(data.getvalue(),tmp_path)

def test_public_app_has_no_upload_and_renders_actual_replay():
    at=AppTest.from_file(str(ROOT/"public_app.py"), default_timeout=20).run()
    assert not at.exception
    assert not at.get("file_uploader")
    assert any("59.2%" in m.value for m in at.metric)
    assert at.radio[0].value.startswith("Candidate 1")
    at.radio[1].set_value("Model only").run()
    assert not at.exception
    at.radio[0].set_value("Candidate 2 · axial slice 48").run()
    assert not at.exception


def test_live_upload_requires_private_checkpoint():
    at=AppTest.from_file(str(ROOT/"live_app.py"),default_timeout=20).run()
    assert not at.exception
    if not (ROOT/"runs/detect/runs/expanded_25d/weights/best.pt").is_file():
        assert at.error
