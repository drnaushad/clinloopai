"""Hand-authored mixed protocol challenges outside the frozen cohort."""

import pytest
from copy import deepcopy
from .policy import evaluate_packet
from .run import fixture, digest, bind, proofs


def example(mode="", lang="en"):
    common = dict(patient="Dev-검증", site=17, episode="Dev2", action="ct")
    c = dict(common, targets=["A", "B", "C"], start=1, cutoff=150)

    def chain(name):
        return [
            dict(
                common,
                key=name + str(i),
                target=name,
                chain=name,
                v=5,
                day=10 + i * 30,
                known=15 + i * 30,
                kind=stage,
                valid=True,
                parent=[name + str(i - 1), 5] if i else None,
            )
            for i, stage in enumerate(("performed", "reported", "reviewed"))
        ]

    full = chain("A") + chain("B") + chain("C")
    a, b, z = full[1], full[4], full[7]
    old = dict(a, v=1)
    signed = [("superseded", old, a)]
    seen = [x for x in full if x not in (a, b)]
    if mode == "artifact":
        seen.append(a)
        old = dict(a, valid=False)
        signed = [("artifact", old, a)]
    if mode == "same":
        for row in full[3:6]:
            row["target"] = "C"
    prior = dict(b, v=3, day=38, known=49)
    if mode == "date":
        prior["known"] = b["known"]
    if mode == "late":
        prior["known"] = 71
    if mode == "cross":
        prior["known"] = 39
    if mode == "early":
        prior["day"] = 14
    if mode == "withdrawn":
        prior["valid"] = False
    if mode == "unknown":
        prior["v"] = None
    if mode == "higher":
        prior["v"] = 6
    if mode == "wrong_episode":
        prior["episode"] = "Else"
    if mode == "bad_direct":
        old["day"] += 1
    if mode == "fork":
        seen.append(dict(prior, known=51))
    if mode == "overlap":
        signed.append(("superseded", prior, b))
    later = dict(z, valid=False, v=6)
    if mode == "link":
        later["parent"] = ["B0", 5]
    if mode == "chain":
        later["chain"] = "B"
    if mode == "retarget":
        later["target"] = "B"
    seen.extend([old, prior, later])
    args, options, kw = fixture(c, full, seen, full, full[::-1], signed, lang)
    ticket = bind(args[0], options["replacement"][0], kw["retry"][0], args[3])

    def pair(tag):
        return [[tag, digest(prior), digest(b)]]

    audit = dict(
        role="availability-audit-v1", binding=ticket, decisions=pair("availability")
    )
    dates = dict(
        role="independent-event-day-v1",
        binding=digest(["event-day-v1", ticket, audit]),
        decisions=pair("correct_event_day"),
    )
    joint = dict(
        role="independent-joint-time-v1",
        binding=digest(["joint-time-v1", ticket, audit, dates]),
        decisions=pair("correct_both_times"),
    )
    kw.update(auditor=lambda _: audit, dates=lambda _: dates)
    if mode != "date":
        kw["joint"] = lambda _: joint
    return args, options, kw


def apply(data):
    a, o, k = data
    return evaluate_packet(a, o, **k)


def targets(z):
    return {t for t, p in proofs(z)}


@pytest.mark.parametrize("mode", ["", "date", "artifact"])
def test_success(mode):
    data = example(mode)
    before = deepcopy(data[0])
    baseline, new = apply(data)
    assert targets(baseline) == {"A"} and targets(new) == {"A", "B"}
    assert before == data[0] and (baseline, new) == apply(example(mode, "ko"))
    assert new["trace"]["cleared"] == ["B1"] and new["excluded"] == ["C1"]
    assert new["flagged"] and not new["clinical_use"]


@pytest.mark.parametrize(
    "mode",
    [
        "late",
        "cross",
        "early",
        "withdrawn",
        "unknown",
        "higher",
        "wrong_episode",
        "bad_direct",
        "fork",
        "overlap",
        "link",
        "chain",
        "same",
        "retarget",
    ],
)
def test_hold(mode):
    old, new = apply(example(mode))
    assert old == new and "B" not in targets(new)


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "stale",
        "wrong_role",
        "duplicate",
        "foreign",
        "expired",
        "replaced",
        "malformed",
        "offline",
        "prior",
        "register",
        "first",
        "retry",
        "issuer",
        "wrong_action",
        "direct",
        "downgrade",
    ],
)
def test_evidence(fault):
    data = example()
    args, options, kw = data
    scope = digest(args[0]["c"])
    issuer = kw["issuer"](scope)
    cert = kw["joint"](scope)

    def offline(_):
        raise OSError()

    if fault == "missing":
        kw["joint"] = None
    if fault == "stale":
        cert["binding"] = "0" * 64
    if fault == "wrong_role":
        cert["role"] = "independent-resolution-v1"
    if fault == "duplicate":
        cert["decisions"] *= 2
    if fault == "foreign":
        cert["decisions"][0][2] = "0" * 64
    if fault == "expired":
        issuer["custody"]["current"]["epoch"] = 6
    if fault == "replaced":
        kw["dates"](scope)["role"] = "other"
    if fault == "malformed":
        cert["extra"] = False
    if fault == "offline":
        kw["joint"] = offline
    if fault == "prior":
        issuer["custody"]["prior"]["head"] = "0" * 64
    if fault == "register":
        issuer["register"]["manifest"]["keys"].pop("B1")
    if fault == "first":
        options["replacement"][1][0] += " "
    if fault == "retry":
        kw["retry"][1][0] += " "
    if fault == "issuer":
        kw["issuer"] = None
    if fault == "wrong_action":
        cert["decisions"][0][0] = "availability"
    if fault == "direct":
        kw["resolver"](scope)["binding"] = "0" * 64
    if fault == "downgrade":
        kw["dates"] = None
    old, new = apply(data)
    assert old == new and "B" not in targets(new)
