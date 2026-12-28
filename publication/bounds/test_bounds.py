"""Adversarial fictional development data independent of the scored generator."""

from copy import deepcopy
import pytest
from .run import fixture, digest, bind, proofs
from .policy import resolve


def sample(mode="", lang="ko"):
    s = dict(patient="가상-D", episode="Delta", site=29, action="ct")
    c = dict(s, targets=["A", "B", "C"], start=5, cutoff=190)

    def chain(t):
        return [
            dict(
                s,
                target=t,
                chain=t,
                key=t + str(k),
                day=20 + 40 * k,
                known=25 + 40 * k,
                kind=kind,
                valid=True,
                parent=[t + str(k - 1), 8] if k else None,
                v=8,
            )
            for k, kind in enumerate(("performed", "reported", "reviewed"))
        ]

    full = chain("A") + chain("B") + chain("C")
    a, b = full[1], full[4]
    x = dict(a, day=23, known=70, v=2)
    y = dict(b, day=57, known=69, v=3)
    if mode == "late":
        x.update(day=55, known=102)
    if mode == "cross":
        x.update(day=52, known=54)
    if mode == "edge":
        y.update(day=25, known=100)
    if mode == "target":
        for z in full[3:6] + [y]:
            z["target"] = "A"
    if mode == "link":
        x["parent"] = ["B0", 8]
    if mode == "episode":
        x["episode"] = "Other"
    if mode == "chain":
        x["chain"] = "B"
    if mode == "void":
        x["valid"] = False
    if mode == "higher":
        x["v"] = 10
    if mode == "unknown":
        x["v"] = None
    if mode == "single":
        x["day"] = 60
    seen = [z for z in full if z != a and z != b] + [x, y]
    if mode == "fork":
        seen.append(dict(y, day=56))
    if mode == "bridge":
        seen.append(dict(a, chain="B", v=12, valid=False))
    if mode == "parent":
        seen.append(dict(a, parent=["B0", 8], v=12, valid=False))
    args, opts, kw = fixture(c, full, seen, full, full[::-1], [], lang)
    ticket = bind(args[0], opts["replacement"][0], kw["retry"][0], args[3])

    def records(tag):
        return [[tag, digest(x), digest(a)], [tag, digest(y), digest(b)]]

    audit = dict(
        role="availability-audit-v1", binding=ticket, decisions=records("availability")
    )
    dates = dict(
        role="independent-event-day-v1",
        binding=digest(["event-day-v1", ticket, audit]),
        decisions=records("correct_event_day"),
    )
    joint = dict(
        role="independent-joint-time-v1",
        binding=digest(["joint-time-v1", ticket, audit, dates]),
        decisions=records("correct_both_times"),
    )
    kw.update(auditor=lambda _: audit, dates=lambda _: dates, joint=lambda _: joint)
    return args, opts, kw


def apply(data):
    args, opts, kw = data
    return resolve(args, opts, **kw)


def states(data):
    return ["".join(sorted(t for t, p in proofs(z))) for z in apply(data)]


@pytest.mark.parametrize("mode", ["", "late", "cross", "edge"])
def test_isolate(mode):
    data = sample(mode)
    snapshot = deepcopy(data[0])
    assert states(data) == ["C", "BC"]
    first, new = apply(data)
    assert (first, new) == apply(sample(mode, "en")) and snapshot == data[0]
    assert new["excluded"] == ["A1"] and new["flagged"] and not new["clinical_use"]
    assert new["joint_review"]["cleared"] == ["B1"]


@pytest.mark.parametrize(
    "mode",
    [
        "target",
        "link",
        "chain",
        "void",
        "higher",
        "unknown",
        "fork",
        "bridge",
        "parent",
    ],
)
def test_hold(mode):
    assert states(sample(mode)) == ["C", "C"]


@pytest.mark.parametrize(
    "fault",
    [
        "offline",
        "stale",
        "role",
        "tag",
        "duplicate",
        "swap",
        "foreign",
        "order",
        "first",
        "again",
        "pin",
        "epoch",
        "rollback",
        "scope",
        "missing",
        "authority",
    ],
)
def test_tamper(fault):
    data = sample()
    args, opts, kw = data
    cert = kw["joint"](None)
    issuer = kw["issuer"](digest(args[0]["c"]))

    def offline(_):
        raise OSError()

    if fault == "offline":
        kw["joint"] = offline
    if fault == "stale":
        cert["binding"] = "0" * 64
    if fault == "role":
        cert["role"] = "registry"
    if fault == "tag":
        cert["decisions"][0][0] = "availability"
    if fault == "duplicate":
        cert["decisions"].append(cert["decisions"][0])
    if fault == "swap":
        cert["decisions"][0][2] = cert["decisions"][1][2]
    if fault == "foreign":
        cert["decisions"][0][1] = "0" * 64
    if fault == "order":
        kw["dates"](None)["decisions"].reverse()
    if fault == "first":
        opts["replacement"][1][0] += " "
    if fault == "again":
        kw["retry"][1][0] += " "
    if fault == "pin":
        issuer["binding"] = "0" * 64
    if fault == "epoch":
        issuer["custody"]["current"]["epoch"] = 6
    if fault == "rollback":
        issuer["custody"]["prior"]["head"] = "0" * 64
    if fault == "scope":
        kw["retry"][0]["c"] = dict(args[0]["c"], site=50)
    if fault == "missing":
        kw["issuer"] = None
    if fault == "authority":
        opts["authority"] = None
    assert states(data) == ["C", "C"]


def test_existing_clock_credit():
    # A clock-only correction has its own valid availability receipt.
    first, new = apply(sample("single"))
    assert first == new and states(sample("single")) == ["AC", "AC"]


def test_episode():
    assert states(sample("episode")) == ["C", "C"]
