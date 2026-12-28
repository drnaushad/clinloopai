"""Counterexamples for the optional research reissue boundary."""

from copy import deepcopy
import pytest
from .run import capture, cases, inputs, digest, proofs, verify
from .policy import binding

fixtures = {
    i[1]: (c, full, seen, new, disp, labels)
    for i, c, full, seen, new, disp, labels in cases()
    if i[2:] == [1, 1, 1, 0]
}


def sample(name):
    c, full, seen, new, disp, labels = deepcopy(fixtures[name])
    args, kw = inputs(c, full, seen, new, disp, "ko")
    return args, kw, labels


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "expired",
        "prior",
        "register",
        "malformed",
        "wrong_patient",
        "other_receipt",
        "different_role",
        "foreign_notice",
        "broken_transport",
        "replay",
        "offline",
    ],
)
def test_renewal_veto(fault):
    args, kw, labels = sample("gap")
    p, _, _, log = args
    q, notes = kw["replacement"]
    rec = kw["authority"](digest(p["c"]))

    def offline(_):
        raise OSError()

    if fault == "missing":
        kw["authority"] = None
    if fault == "expired":
        rec["custody"]["current"]["epoch"] = 3
    if fault == "prior":
        rec["custody"]["prior"] = capture(p["c"], fixtures["gap"][1], 2)[1]
    if fault == "register":
        rec["register"]["manifest"]["keys"].pop(
            next(iter(rec["register"]["manifest"]["keys"]))
        )
    if fault == "malformed":
        kw["authority"] = lambda _: None
    if fault == "wrong_patient":
        q["c"] = dict(q["c"], patient="unrelated")
    if fault == "different_role":
        rec["role"] = "export"
    if fault == "foreign_notice":
        notes[0] += " "
    if fault == "broken_transport":
        q["pins"]["journal"] = "0" * 64
    if fault == "replay":
        q["epoch"] = 3
    if fault == "offline":
        kw["authority"] = offline
    rec["binding"] = binding(p, q, log) if fault != "other_receipt" else "0" * 64
    out = verify(*args, **kw)
    assert not out["recovered"] and proofs(out) == labels[1] and len(out["paths"]) == 2


@pytest.mark.parametrize(
    "fault", ["absent", "swap", "wrong_role", "extra", "empty", "unbound"]
)
def test_withdrawal_not_outvoted(fault):
    args, kw, labels = sample("both")
    proof = kw["adjudicator"](digest(args[0]["c"]))
    if fault == "absent":
        kw["adjudicator"] = None
    if fault == "swap":
        proof["rejected"] = [digest(args[0]["rows"][0]), "0" * 64]
    if fault == "wrong_role":
        proof["role"] = "independent-reissue-v1"
    if fault == "extra":
        proof["extra"] = True
    if fault == "empty":
        proof["rejected"] = []
    if fault == "unbound":
        proof["binding"] = "0" * 64
    assert proofs(verify(*args, **kw)) == labels[1]


@pytest.mark.parametrize("family", ["gap", "double_gap", "both", "artifact"])
def test_exact_replay(family):
    args, kw, labels = sample(family)
    before = digest([args, kw["replacement"]])
    out = verify(*args, **kw)
    assert out == verify(*args, **kw) and proofs(out) == labels[0]
    assert out["flagged"] and out["prior_exclusions"] and not out["clinical_use"]
    assert digest([args, kw["replacement"]]) == before


@pytest.mark.parametrize(
    "family",
    [
        "future_void",
        "stale_after_gap",
        "withheld_void",
        "unknown",
        "real_conflict",
        "new_episode",
        "different_target",
        "incomplete_reissue",
    ],
)
def test_even_disposition_cannot_override_version(family):
    args, kw, labels = sample(family)
    p, _, _, log = args
    q, _ = kw["replacement"]
    extras = set(map(digest, p["rows"])) - set(map(digest, q["rows"]))
    kw["adjudicator"] = lambda _: dict(
        role="transport-error-v1", binding=binding(p, q, log), rejected=sorted(extras)
    )
    assert proofs(verify(*args, **kw)) == labels[1]


def test_shared_failure_control():
    c, full, seen, _, _, labels = fixtures["withheld_void"]
    args, kw = inputs(c, seen, seen, seen, [], "en")
    # Even all matching digests cannot establish event capture.
    assert proofs(verify(*args, **kw)) - labels[0]
