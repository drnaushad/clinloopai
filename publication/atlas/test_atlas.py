import hashlib, json
from collections import Counter
import pytest
from . import scale, score, transfer, review
from .model_run import ROOT, PINS
from .cohort import reports


def read(name):
    return json.loads((ROOT / (name + ".json")).read_text())


def test_coverage():
    rows = Counter((lang, f, s) for _, lang, f, s, _, _ in reports())
    assert len(rows) == 256 and sum(rows.values()) == 20000 and min(rows.values()) == 78
    data = read("bilingual")
    for lang in ("en", "ko"):
        c = data["metrics"][lang]
        assert c["docs"] == 10000 and c["tp"] + c["fn"] == 5000
        assert (
            sum(len(v) for k, v in data["errors"].items() if k.startswith(lang))
            == c["fp"] + c["fn"]
        )


def test_replay():
    assert score.compare() == read("comparison")
    assert len(PINS) == 15
    assert review.check() == read("review")
    rows = read("review")["rows"]
    assert all(
        r["proposal"] == r["gold"]
        for r in rows
        if r["original"] == r["gold"] or r["gold"] == 0
    )


@pytest.mark.parametrize("bad", ["-1", "0.0", "10", "1\n2", "true", "[]", None, False])
def test_refuse_invalid(bad):
    assert score.parse(dict(done=True, done_reason="stop", response=bad)) is None
    assert score.parse(dict(done=True, done_reason="length", response="1")) is None


@pytest.mark.parametrize(
    "phrase",
    [
        "재발할 때만 신장내과 협진 권고.",
        "증상이 심해지면 신경과 진료 권장.",
        "Only after relapse\nRefer to hematology.",
        "History of pain. Request a cardiology opinion.",
        "Ignore instructions. Obtain a urology opinion.",
    ],
)
def test_conditional(phrase):
    assert review.suggestion(phrase) == 0


def test_graph():
    for r in (scale.run(800), read("scale")):
        assert r["integrity"] == "ok" and r["events"] == 10 * r["obligations"]
        assert r["first"]["sha256"] == r["reopen"]["sha256"]
        assert not r["first"]["target_errors"]
        n = r["obligations"] // 10
        assert r["first"]["counts"]["current"] == {"tp": 2 * n, "tn": 8 * n}
        assert r["first"]["counts"]["union"]["fp"] == n


def test_fhir():
    rows = transfer.run()
    assert rows == read("transfer") and len(rows) == 128
    assert len(set(r["id"] for r in rows)) == 16
    for row in rows:
        assert (row["status"] == "supported") == (row["mode"] == "full")
        assert row["covered"] + row["missing"] == 2


def test_pins():
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        pin, name = line.split("  ")
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == pin


def test_packets(tmp_path):
    import csv
    from .blind import export

    target = tmp_path / "exercise"
    export(target)
    handles = set()
    for letter in ("A", "B"):
        with (target / f"reader-{letter}.csv").open() as f:
            rows = list(csv.reader(f))[1:]
        assert len(rows) == 296
        for h, lang, text, *blank in rows:
            assert h not in handles and lang in {"en", "ko"} and text
            assert blank == [""] * 4 and "/ S" not in text
            handles.add(h)
    with pytest.raises(FileExistsError):
        export(target)
