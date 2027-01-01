import json
import sys
from types import SimpleNamespace

import numpy as np
import pytest

import train
import evaluate
from nodules.detector import predict


def test_training_resolution_and_context(monkeypatch):
    calls = []
    model = SimpleNamespace(train=lambda **kw: calls.append(kw))
    monkeypatch.setitem(sys.modules, "ultralytics", SimpleNamespace(YOLO=lambda _: model))
    monkeypatch.setattr(sys, "argv", ["train.py", "data.yaml", "--imgsz", "1024", "--epochs", "20", "--input-mode", "2.5d"])
    train.main()
    assert calls[0]["imgsz"] == 1024
    assert calls[0]["epochs"] == 20 and calls[0]["patience"] == 15
    assert calls[0]["hsv_h"] == calls[0]["hsv_s"] == 0


def test_inference_resolution_preserves_native_coordinates(monkeypatch):
    calls = []
    class Tensor:
        def __init__(self, values): self.values = values
        def cpu(self): return self
        def tolist(self): return self.values
    def fake_predict(image, **kw):
        calls.append((image.shape, kw))
        return [SimpleNamespace(boxes=SimpleNamespace(xyxy=Tensor([[10, 20, 30, 40]]), conf=Tensor([.9])))]
    monkeypatch.setitem(sys.modules, "ultralytics", SimpleNamespace(YOLO=lambda _: SimpleNamespace(predict=fake_predict)))
    boxes = predict(np.zeros((2, 64, 64)), "model.pt", input_mode="2.5d", imgsz=1024)
    assert len(boxes) == 2
    assert calls[0][0] == (64, 64, 3) and calls[0][1]["imgsz"] == 1024
    assert (boxes[0].x1, boxes[0].y1, boxes[0].x2, boxes[0].y2) == (10, 20, 30, 40)


def test_validation_guard_rejects_test_patient_before_inference(tmp_path, monkeypatch):
    split = tmp_path / "split.json"
    split.write_text(json.dumps({"a": "val", "b": "test"}))
    manifest = tmp_path / "manifest.csv"
    manifest.write_text("patient_id\na\nb\n")
    monkeypatch.setattr(sys, "argv", ["evaluate.py", "--manifest", str(manifest), "--weights", "model.pt", "--validation-split", str(split)])
    with pytest.raises(ValueError, match="exactly the frozen validation"):
        evaluate.main()
