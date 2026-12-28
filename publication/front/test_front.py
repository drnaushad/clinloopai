"""Manual mixed-authority challenges separate from the generated cases."""

from copy import deepcopy
import pytest
from .policy import compare
from .run import bind, fixture, proofs, digest


def example(mode="clock", lang="ko"):
    scope = dict(patient="Pair-시험", episode="E2", action="ct", site=17)
    c = dict(scope, targets=["A", "B", "C"], start=5, cutoff=200)

    def chain(t):
        return [
            dict(
                scope,
                kind=stage,
                target=t,
                chain=t,
                day=20 + 40 * i,
                known=25 + 40 * i,
                key=t + str(i),
                parent=[t + str(i - 1), 9] if i else None,
                valid=True,
                v=9,
            )
            for i, stage in enumerate(("performed", "reported", "reviewed"))
        ]

    full = chain("A") + chain("B") + chain("C")
    a, b, z = full[1], full[4], full[7]
    early = dict(a, day=15, known=70, v=4)
    good = dict(b, day=57, known=72, v=3)
    other = dict(z, known=70, v=2) if mode != "date" else dict(z, day=58, v=2)
    if mode == "same":
        for x in full[3:6] + [good]:
            x["target"] = "A"
    if mode == "changed":
        good["episode"] = "Other"
    if mode == "newer":
        good["v"] = 10
    if mode == "void":
        good["valid"] = False
    if mode == "late":
        good["known"] = 101
    if mode == "cross":
        good["known"] = 58
    if mode == "previous":
        good["day"] = 23
    seen = [x for x in full if x not in (a, b, z)] + [early, good, other]
    if mode == "fork":
        seen.append(dict(good, known=71))
    if mode == "bridge":
        seen.append(dict(a, parent=["B0", 9], valid=False, v=11))
    if mode == "transitive":
        seen.extend(
            [
                dict(a, chain="Z", v=11, valid=False),
                dict(b, chain="Z", v=11, valid=False),
            ]
        )
    args, opts, kw = fixture(c, full, seen, full, full[::-1], [], lang)
    ticket = bind(args[0], opts["replacement"][0], kw["retry"][0], args[3])
    pairs = [(early, a), (good, b), (other, z)]

    def records(tag, n):
        return [[tag, digest(x), digest(y)] for x, y in pairs[:n]]

    audit = dict(
        role="availability-audit-v1",
        binding=ticket,
        decisions=records("availability", 3),
    )
    dates = dict(
        role="independent-event-day-v1",
        binding=digest(["event-day-v1", ticket, audit]),
        decisions=records("correct_event_day", 3 if mode == "date" else 2),
    )
    joint = dict(
        role="independent-joint-time-v1",
        binding=digest(["joint-time-v1", ticket, audit, dates]),
        decisions=records("correct_both_times", 2),
    )
    kw.update(auditor=lambda _: audit, dates=lambda _: dates, joint=lambda _: joint)
    return args, opts, kw


def apply(data):
    a, o, k = data
    return compare(a, o, **k)


def targets(data):
    return ["".join(sorted(t for t, p in proofs(ans))) for ans in apply(data)]


@pytest.mark.parametrize("mode", ["clock", "date"])
def test_gain(mode):
    data = example(mode)
    original = deepcopy(data[0])
    assert targets(data) == ["C", "BC"]
    prior, candidate = apply(data)
    assert original == data[0] and (prior, candidate) == apply(example(mode, "en"))
    assert candidate["mixed_receipt"]["cleared"] == ["B1"]
    assert (
        candidate["excluded"] == ["A1"]
        and candidate["flagged"]
        and not candidate["clinical_use"]
    )


@pytest.mark.parametrize(
    "mode",
    [
        "same",
        "changed",
        "newer",
        "void",
        "late",
        "cross",
        "previous",
        "fork",
        "bridge",
        "transitive",
    ],
)
def test_hold(mode):
    first, last = apply(example(mode))
    assert first == last and "B" not in targets(example(mode))[1]


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "empty",
        "duplicate",
        "tag",
        "binding",
        "role",
        "order",
        "foreign",
        "mismatch",
        "absent",
        "authority",
        "pin",
        "rollback",
        "issuer",
        "epoch",
        "scope",
        "register",
        "first",
        "retry",
        "offline",
        "receipt",
    ],
)
def test_pins(fault):
    data = example()
    args, opts, kw = data
    cert = kw["joint"](None)
    doc = kw["issuer"](digest(args[0]["c"]))

    def offline(_):
        raise OSError()

    if fault == "missing":
        kw["joint"] = None
    if fault == "empty":
        cert["decisions"] = []
    if fault == "duplicate":
        cert["decisions"].append(cert["decisions"][0])
    if fault == "tag":
        cert["decisions"][0][0] = "clock"
    if fault == "binding":
        cert["binding"] = "0" * 64
    if fault == "role":
        cert["role"] = "issuer"
    if fault == "order":
        kw["dates"](None)["decisions"].reverse()
    if fault == "foreign":
        cert["decisions"][0][1] = "1" * 64
    if fault == "mismatch":
        cert["decisions"][0][2] = cert["decisions"][1][2]
    if fault == "absent":
        cert["decisions"].pop()
    if fault == "authority":
        opts["authority"] = None
    if fault == "pin":
        doc["binding"] = "0" * 64
    if fault == "rollback":
        doc["custody"]["prior"]["head"] = "0" * 64
    if fault == "issuer":
        kw["issuer"] = None
    if fault == "epoch":
        doc["custody"]["current"]["epoch"] = 4
    if fault == "scope":
        kw["retry"][0]["c"] = dict(args[0]["c"], site=3)
    if fault == "register":
        doc["register"]["manifest"]["keys"].pop("A1")
    if fault == "first":
        opts["replacement"][1][0] += " "
    if fault == "retry":
        kw["retry"][1][0] += " "
    if fault == "offline":
        kw["joint"] = offline
    if fault == "receipt":
        cert["extra"] = True
    old, candidate = apply(data)
    assert old == candidate and "B" not in {t for t, p in proofs(candidate)}
