from pathlib import Path
import json, pytest
from .run import cases, run
from .policy import review, digest
from .study import cards, score

root = Path(__file__).parent


def test_replay():
    records, totals = run()
    assert totals == json.loads((root / "totals.json").read_text())
    assert records == [
        json.loads(x) for x in (root / "packets.jsonl").read_text().splitlines()
    ]
    assert totals["full/scoped"]["spurious_paths"] == 0
    assert totals["common_cause/scoped"]["spurious_paths"] == 72
    assert totals["full/scoped"]["retained"] == 168


@pytest.mark.parametrize(
    "fault",
    [
        "patient",
        "site",
        "epoch",
        "pin",
        "unexpected",
        "corrupt",
        "primary",
        "future",
        "bad_key",
        "cutoff",
        "role",
        "version",
    ],
)
def test_fail_closed(fault):
    *_, args = next(cases())
    if fault in ("patient", "site", "cutoff"):
        args["c"][fault] = 42
    if fault == "epoch":
        args["epoch"] = True
    if fault == "pin":
        args["pins"]["journal"] = "bad"
    if fault == "unexpected":
        args["ledger"]["extra"] = True
    if fault == "corrupt":
        args["rows"][0]["valid"] = 1
    if fault == "primary":
        args["primary"] = None
    if fault == "future":
        args["rows"][0]["known"] = 999
    if fault == "bad_key":
        args["ledger"]["manifest"]["keys"]["A0"] = []
    if fault == "role":
        args["ledger"]["origin"] = "export"
    if fault == "version":
        args["rows"][0]["v"] = False
    if fault in ("bad_key", "role", "unexpected"):
        args["pins"]["journal"] = digest(args["ledger"])
    r = review(**args)
    assert (
        r["state"] == "hold"
        and not r["paths"]
        and r["flagged"]
        and not r["clinical_use"]
    )


def test_balance_and_missing():
    rows = list(cards())
    assert len(rows) == 16
    assert len(set((r["language"], r["arm"], r["family"]) for r in rows)) == 16
    # Explicit mathematical fixtures for missing and invalid responses only.
    ref = {r["code"]: dict(adjudicated=True, valid=["C"], invalid=["A"]) for r in rows}
    totals = score(rows, {}, ref)
    assert sum(c["missing"] for c in totals.values()) == 16
    assert score(rows, {rows[0]["code"]: ["A"]}, ref)[("en", 0)]["unsafe"] == 1
    with pytest.raises(ValueError):
        score(rows, {}, {})
    with pytest.raises(ValueError):
        score(rows, {rows[0]["code"]: ["?", "C"]}, ref)
