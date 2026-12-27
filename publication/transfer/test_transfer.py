from pathlib import Path
import json, pytest
from .experiment import case, run
from .guard import digest, inventory, reconcile


def test_registered_contrasts():
    data = run()
    assert json.loads(json.dumps(data)) == json.loads(
        Path(__file__).with_name("results.json").read_text()
    )
    assert data["upstream_failure"]["supported"] == ["A"]
    for r in data["results"]:
        assert r["outcomes"]["scoped"]["spurious_paths"] == 0
        if r["family"] == "same_count_substitution":
            assert r["outcomes"]["count"]["spurious_paths"] == 1
        if r["family"] == "lost_void" and r["alternative"]:
            assert r["outcomes"]["received"]["hidden_error"] == 1
            assert r["outcomes"]["scoped"]["paths"] == r["source_paths"]


@pytest.mark.parametrize(
    "fault",
    [
        "pin",
        "patient",
        "site",
        "cutoff",
        "malformed",
        "version",
        "foreign",
        "absent",
        "empty",
        "bad_hash",
        "schema",
    ],
)
def test_hold(fault):
    c, full, obs = case("intact", 1, 1, 1)
    inv = inventory(c, full)
    pin = digest(inv)
    if fault == "pin":
        pin = None
    if fault == "patient":
        c["patient"] = "other"
    if fault == "site":
        c["site"] += 1
    if fault == "cutoff":
        c["cutoff"] += 1
    if fault == "malformed":
        obs[0]["parent"] = ["k", False]
    if fault == "version":
        obs[0]["v"] = 0
    if fault == "foreign":
        obs[0]["site"] += 1
    if fault == "absent":
        inv = None
    if fault == "empty":
        inv["keys"] = {}
        pin = digest(inv)
    if fault == "bad_hash":
        inv["keys"]["A0"] = ["incorrect"]
        pin = digest(inv)
    if fault == "schema":
        inv["schema"] = "unknown"
        pin = digest(inv)
    out = reconcile(c, obs, inv, pin)
    assert (
        out["state"] == "hold"
        and out["flagged"]
        and not out["paths"]
        and not out["clinical_use"]
    )


def test_full_outage_and_restoration():
    c, full, obs = case("lost_void", 1, 1, 1)
    inv = inventory(c, full)
    pin = digest(inv)
    assert not reconcile(c, [], inv, pin)["supported"]
    observed = reconcile(c, obs, inv, pin)
    assert observed["state"] == "reconcile" and len(observed["paths"]["A"]) == 1
    assert reconcile(c, full, inv, pin)["state"] == "inventory_matched"
    assert observed["state"] == "reconcile"
