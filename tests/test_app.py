from pathlib import Path
from streamlit.testing.v1 import AppTest

def test_review_flow():
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py")).run()
    assert not app.exception
    app.radio(key="decision-0").set_value("Accept").run()
    app.sidebar.radio[0].set_value("Accepted findings").run()
    assert not app.exception
    content=" ".join(m.value for m in app.markdown)
    assert "Finding 1" in content and "Finding 2" not in content
