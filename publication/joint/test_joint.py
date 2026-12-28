"""Independent synthetic counterexamples for multi-date review."""

from copy import deepcopy
import pytest
from .run import fixture, bind, digest, proofs
from .policy import compare


def sample(mode="joint", lang="ko"):
    core = dict(patient="Dev-세", site=15, episode="Study", action="echo")
    c = dict(core, targets=["A", "B", "C"], start=5, cutoff=160)

    def group(t):
        return [
            dict(
                core,
                key=t + str(k),
                target=t,
                chain=t,
                v=8,
                valid=True,
                kind=kind,
                day=20 + k * 30,
                known=25 + k * 30,
                parent=[t + str(k - 1), 8] if k else None,
            )
            for k, kind in enumerate(("performed", "reported", "reviewed"))
        ]

    full = group("A") + group("B") + group("C")
    a, b = full[1], full[4]
    x, y = dict(a, v=4, day=45, known=60), dict(b, v=2, day=49)
    if mode == "parent":
        x["day"] = 24
    if mode == "child":
        x["known"] = 81
    if mode == "edge":
        x.update(day=25, known=80)
    if mode == "cross":
        x.update(day=42, known=46)
    if mode == "target":
        x["target"] = "B"
    if mode == "chain":
        x["chain"] = "B"
    if mode == "link":
        x["parent"] = ["B0", 8]
    if mode == "later":
        x["v"] = 10
    if mode == "void":
        x["valid"] = False
    if mode == "unknown":
        x["v"] = None
    seen = [z for z in full if z not in (a, b)] + [x, y]
    decisions = [(x, a), (y, b)]
    if mode == "fork":
        alt = dict(y, day=48)
        seen.append(alt)
        decisions.append((alt, b))
    args, opts, kw = fixture(c, full, seen, full, full[::-1], [], lang)
    ticket = bind(args[0], opts["replacement"][0], kw["retry"][0], args[3])
    doc = dict(
        role="availability-audit-v1",
        binding=ticket,
        decisions=[["availability", digest(u), digest(v)] for u, v in decisions],
    )
    dates = dict(
        role="independent-event-day-v1",
        binding=digest(["event-day-v1", ticket, doc]),
        decisions=[["correct_event_day", digest(u), digest(v)] for u, v in decisions],
    )
    joint = dict(
        role="independent-joint-time-v1",
        binding=digest(["joint-time-v1", ticket, doc, dates]),
        decisions=[["correct_both_times", digest(x), digest(a)]],
    )
    kw.update(auditor=lambda _: doc, dates=lambda _: dates, joint=lambda _: joint)
    return args, opts, kw


def read(data):
    args, opts, kw = data
    return compare(args, opts, **kw)


def states(data):
    return ["".join(sorted(t for t, p in proofs(out))) for out in read(data)]


@pytest.mark.parametrize("mode", ["joint", "edge"])
def test_positive(mode):
    data = sample(mode)
    before = deepcopy(data[0])
    assert states(data) == ["C", "BC", "ABC"]
    result = read(data)
    assert result == read(sample(mode, "en")) and before == data[0]
    assert all(z["flagged"] and not z["clinical_use"] for z in result)
    assert result[1]["excluded"] == ["A1"] and result[2]["excluded"] == []


@pytest.mark.parametrize(
    "mode", ["parent", "child", "cross", "later", "unknown", "void"]
)
def test_invalid(mode):
    assert states(sample(mode)) == ["C", "BC", "BC"]


@pytest.mark.parametrize("mode", ["chain", "target", "link"])
def test_dependency(mode):
    assert states(sample(mode)) == ["C"] * 3


def test_fork():
    assert states(sample("fork")) == ["C", "C", "AC"]


@pytest.mark.parametrize(
    "fault",
    ["absent", "offline", "stale", "role", "duplicate", "wrong", "tag", "order"],
)
def test_joint_receipt(fault):
    data = sample()
    kw = data[2]
    cert = kw["joint"](None)

    def offline(_):
        raise OSError()

    if fault == "absent":
        kw["joint"] = None
    if fault == "offline":
        kw["joint"] = offline
    if fault == "stale":
        cert["binding"] = "0" * 64
    if fault == "role":
        cert["role"] = "issuer"
    if fault == "duplicate":
        cert["decisions"] *= 2
    if fault == "wrong":
        cert["decisions"][0][2] = kw["dates"](None)["decisions"][1][2]
    if fault == "tag":
        cert["decisions"][0][0] = "correct_event_day"
    if fault == "order":
        kw["dates"](None)["decisions"].reverse()
    assert states(data) == ["C", "BC", "BC"]


@pytest.mark.parametrize(
    "fault",
    [
        "dates",
        "audit",
        "register",
        "previous",
        "first",
        "retry",
        "duplicate",
        "scope",
        "receipt",
        "missing",
        "authority",
        "expiry",
    ],
)
def test_envelope(fault):
    data = sample()
    args, opts, kw = data
    rec = kw["issuer"](digest(args[0]["c"]))
    if fault == "dates":
        kw["dates"](None)["binding"] = "0" * 64
    if fault == "audit":
        kw["auditor"](None)["binding"] = "0" * 64
    if fault == "register":
        rec["register"]["manifest"]["keys"].pop("A1")
    if fault == "previous":
        rec["custody"]["prior"]["head"] = "0" * 64
    if fault == "first":
        opts["replacement"][1][0] += " "
    if fault == "retry":
        kw["retry"][1][0] += " "
    if fault == "duplicate":
        kw["dates"](None)["decisions"] *= 2
    if fault == "scope":
        kw["retry"][0]["c"] = dict(args[0]["c"], site=100)
    if fault == "receipt":
        rec["binding"] = "0" * 64
    if fault == "missing":
        kw["issuer"] = None
    if fault == "authority":
        opts["authority"] = None
    if fault == "expiry":
        rec["custody"]["current"]["epoch"] = 3
    assert states(data) == ["C"] * 3


def test_repeat_unresolved():
    data = sample()
    records = data[2]["dates"](None)["decisions"]
    records.append(records[0])
    assert states(data) == ["C"] * 3
