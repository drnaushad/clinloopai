import json
from pathlib import Path
import pytest
from . import gate, timeline


def test_replay():
    assert timeline.run() == json.loads(
        (gate.ROOT / "publication/timeline.json").read_text()
    )
    assert gate.verify()["submission_ready"] is False


def test_tamper_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    (tmp_path / "study").mkdir()
    (tmp_path / "study/SHA256SUMS").write_text("changed")
    with pytest.raises(ValueError):
        gate.verify()


def test_staged_blockers(monkeypatch):
    for path in [
        "study/results.json",
        "experiments_collab/labels.json",
        "publication/timeline.json",
        "raw.dcm",
        "key.pem",
        ".env",
    ]:
        monkeypatch.setattr(
            gate.subprocess, "check_output", lambda *a, **k: path.encode()
        )
        with pytest.raises(ValueError):
            gate.staged()
