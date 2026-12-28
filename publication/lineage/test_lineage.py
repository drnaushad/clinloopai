"""Development fixtures separate from the scored histories."""

from copy import deepcopy
import pytest
from .run import fixture, bind, proofs, digest
from .policy import read


def sample(mode="day", lang="ko"):
    scope = dict(patient="Development-쌍", site=39, episode="Case5", action="sample")
    c = dict(scope, start=10, cutoff=250, targets=["A", "B", "C"])

    def group(t):
        return [
            dict(
                scope,
                key=t + str(i),
                target=t,
                chain=t,
                v=9,
                valid=True,
                kind=k,
                day=25 + i * 30,
                known=28 + i * 30,
                parent=[t + str(i - 1), 9] if i else None,
            )
            for i, k in enumerate(("performed", "reported", "reviewed"))
        ]

    full = group("A") + group("B") + group("C")
    a, b = full[1], full[4]
    u, v = dict(a, day=54, v=3), dict(b, known=60, v=4)
    if mode == "premature":
        u["day"] = 27
    if mode == "equal":
        u["day"] = 28
    if mode == "start":
        a = full[0]
        u = dict(a, day=9, v=3)
    if mode == "changed":
        u["known"] += 2
    if mode == "redirect":
        u["target"] = "B"
    if mode == "parent":
        u["parent"] = ["B0", 9]
    if mode == "chain":
        u["chain"] = "B"
    if mode == "void":
        u["valid"] = False
    if mode == "unknown":
        u["v"] = None
    if mode == "later":
        u["v"] = 10
    if mode == "late":
        u = dict(a, v=3, known=86)
    seen = [z for z in full if z != a and z != b] + [u, v]
    edits = [(u, a), (v, b)]
    days = [(u, a)]
    if mode == "fork":
        z = dict(u, day=52)
        seen.append(z)
        edits.append((z, a))
        days.append((z, a))
    args, opts, kw = fixture(c, full, seen, full[::-1], full, [], lang)
    ticket = bind(args[0], opts["replacement"][0], kw["retry"][0], args[3])
    doc = dict(
        role="availability-audit-v1",
        binding=ticket,
        decisions=[["availability", digest(x), digest(y)] for x, y in edits],
    )
    cert = dict(
        role="independent-event-day-v1",
        binding=digest(["event-day-v1", ticket, doc]),
        decisions=[["correct_event_day", digest(x), digest(y)] for x, y in days],
    )
    kw.update(auditor=lambda _: doc, dates=lambda _: cert)
    return args, opts, kw


def apply(data):
    a, o, k = data
    return read(a, o, **k)


def states(data):
    return ["".join(sorted(t for t, p in proofs(ans))) for ans in apply(data)]


@pytest.mark.parametrize("mode", ["day", "equal"])
def test_success(mode):
    data = sample(mode)
    before = deepcopy(data[0])
    assert states(data) == ["C", "BC", "ABC"]
    a, b, d = apply(data)
    assert (a, b, d) == apply(sample(mode, "en")) and before == data[0]
    assert all(not x["clinical_use"] and x["flagged"] for x in (a, b, d))
    assert b["excluded"] == ["A1"] and not d["excluded"]


@pytest.mark.parametrize(
    "mode",
    ["premature", "start", "changed", "void", "unknown", "later", "late", "fork"],
)
def test_hold(mode):
    assert states(sample(mode)) == ["C", "BC", "BC"]


@pytest.mark.parametrize("mode", ["redirect", "parent", "chain"])
def test_connected(mode):
    assert states(sample(mode)) == ["C"] * 3


@pytest.mark.parametrize(
    "mode",
    [
        "missing",
        "unavailable",
        "altered",
        "role",
        "stale",
        "duplicate",
        "order",
        "foreign",
    ],
)
def test_date_record(mode):
    data = sample()
    args, opts, kw = data
    cert = kw["dates"](None)

    def fail(_):
        raise OSError()

    if mode == "missing":
        kw["dates"] = None
    if mode == "unavailable":
        kw["dates"] = fail
    if mode == "altered":
        cert["decisions"][0][0] = "availability"
    if mode == "role":
        cert["role"] = "issuer"
    if mode == "stale":
        cert["binding"] = "0" * 64
    if mode == "duplicate":
        cert["decisions"] *= 2
    if mode == "order":
        kw["auditor"](None)["decisions"].reverse()
    if mode == "foreign":
        cert["decisions"][0][2] = digest(args[0]["rows"][0])
    assert states(data) == ["C", "BC", "BC"]


@pytest.mark.parametrize(
    "mode",
    [
        "receipt",
        "unbound",
        "duplicate",
        "cross_key",
        "register",
        "authority",
        "retry",
        "session",
        "scope",
        "prior",
        "first",
        "missing",
    ],
)
def test_tamper(mode):
    data = sample()
    args, opts, kw = data
    doc = kw["auditor"](None)
    rec = kw["issuer"](digest(args[0]["c"]))
    if mode == "receipt":
        doc["binding"] = "0" * 64
    if mode == "unbound":
        rec["binding"] = "0" * 64
    if mode == "duplicate":
        doc["decisions"] *= 2
    if mode == "cross_key":
        doc["decisions"][0][2] = doc["decisions"][1][2]
    if mode == "register":
        rec["register"]["manifest"]["keys"].pop("A1")
    if mode == "authority":
        opts["authority"] = None
    if mode == "retry":
        kw["retry"][1][0] += " "
    if mode == "session":
        rec["custody"]["current"]["epoch"] = 4
    if mode == "scope":
        kw["retry"][0]["c"] = dict(args[0]["c"], site=800)
    if mode == "prior":
        rec["custody"]["prior"]["head"] = "0" * 64
    if mode == "first":
        opts["replacement"][1][0] += " "
    if mode == "missing":
        kw["issuer"] = None
    assert states(data) == ["C"] * 3
