"""Development counterexamples independent of frozen study generator."""

from copy import deepcopy
import pytest
from .run import fixture, digest, bind, proofs
from .policy import assess


def sample(mode="clock", lang="en"):
    core = dict(site=100, episode="Day1", patient="Dev-가상", action="ct")
    c = dict(core, targets=["A", "B", "C"], start=1, cutoff=120)

    def group(t):
        return [
            dict(
                core,
                chain=t,
                target=t,
                key=t + str(i),
                kind=k,
                v=5,
                day=10 + i * 20,
                known=11 + i * 20,
                valid=True,
                parent=[t + str(i - 1), 5] if i else None,
            )
            for i, k in enumerate(("performed", "reported", "reviewed"))
        ]

    full = group("A") + group("B") + group("C")
    a, b = full[1], full[4]
    seen = full.copy()
    seen.remove(a)
    x = dict(a, v=4, known=32)
    if mode == "late":
        x["known"] = 51
    if mode == "equal":
        x["known"] = 50
    if mode == "changed":
        x["day"] += 1
    if mode == "higher":
        x["v"] = 6
    if mode == "void":
        x["valid"] = False
    if mode == "unknown":
        x["v"] = None
    if mode == "fork":
        seen.append(dict(x, known=33))
    if mode == "parent":
        x["parent"] = ["B0", 5]
    if mode == "target":
        x["target"] = "B"
    if mode == "chain":
        x["chain"] = "B"
    seen.append(x)
    seen.remove(b)
    y = dict(b, v=1)
    seen.append(y)
    args, opts, kw = fixture(
        c, full, seen, full, full[::-1], [("superseded", y, b)], lang
    )
    ticket = bind(args[0], opts["replacement"][0], kw["retry"][0], args[-1])
    decisions = [["availability", digest(x), digest(a)]]
    if mode == "fork":
        decisions.append(["availability", digest(dict(x, known=33)), digest(a)])
    audit = dict(role="availability-audit-v1", binding=ticket, decisions=decisions)
    kw["auditor"] = lambda scope: audit
    return args, opts, kw


def read(data):
    args, opts, kw = data
    return assess(args, opts, **kw)


def targets(data):
    return ["".join(sorted(t for t, p in proofs(r))) for r in read(data)]


@pytest.mark.parametrize("mode", ["clock", "equal"])
def test_valid(mode):
    data = sample(mode)
    prior = deepcopy(data[0])
    assert targets(data) == ["C", "BC", "ABC"]
    result = read(data)
    assert result == read(sample(mode, "ko")) and prior == data[0]
    assert result[1]["excluded"] == ["A1"] and not result[2]["excluded"]
    assert all(z["flagged"] and not z["clinical_use"] for z in result)


@pytest.mark.parametrize(
    "mode", ["late", "changed", "higher", "unknown", "void", "fork"]
)
def test_invalid(mode):
    assert targets(sample(mode)) == ["C", "BC", "BC"]


@pytest.mark.parametrize("mode", ["chain", "target", "parent"])
def test_bridge(mode):
    assert targets(sample(mode)) == ["C"] * 3


@pytest.mark.parametrize(
    "issue",
    [
        "absent",
        "role",
        "binding",
        "duplicate",
        "wrong_hash",
        "foreign",
        "offline",
        "unknown",
    ],
)
def test_bad_audit(issue):
    data = sample()
    args, opts, kw = data
    doc = kw["auditor"](None)

    def offline(_):
        raise OSError()

    if issue == "absent":
        kw["auditor"] = None
    if issue == "offline":
        kw["auditor"] = offline
    if issue == "role":
        doc["role"] = "registry"
    if issue == "binding":
        doc["binding"] = "0" * 64
    if issue == "duplicate":
        doc["decisions"] *= 2
    if issue == "wrong_hash":
        doc["decisions"][0][1] = "0" * 64
    if issue == "foreign":
        doc["decisions"][0][2] = digest(kw["retry"][0]["rows"][0])
    if issue == "unknown":
        doc["decisions"][0][0] = "void"
    assert targets(data) == ["C", "BC", "BC"]


@pytest.mark.parametrize(
    "issue",
    [
        "receipt",
        "first",
        "retry",
        "scope",
        "prior",
        "register",
        "authority",
        "duplicate",
        "missing",
        "binding",
        "role",
        "clock",
    ],
)
def test_integrity(issue):
    data = sample()
    args, opts, kw = data
    scope = digest(args[0]["c"])
    doc = kw["issuer"](scope)
    signed = kw["resolver"](scope)
    if issue == "receipt":
        doc["binding"] = "0" * 64
    if issue == "first":
        opts["replacement"][1][0] += " "
    if issue == "retry":
        kw["retry"][1][0] += " "
    if issue == "scope":
        kw["retry"][0]["c"] = dict(args[0]["c"], site=1)
    if issue == "prior":
        doc["custody"]["prior"]["head"] = "0" * 64
    if issue == "register":
        doc["register"]["manifest"]["keys"].pop("A1")
    if issue == "authority":
        opts["authority"] = None
    if issue == "duplicate":
        signed["decisions"] *= 2
    if issue == "missing":
        kw["issuer"] = None
    if issue == "binding":
        signed["binding"] = "0" * 64
    if issue == "role":
        signed["role"] = "issuer"
    if issue == "clock":
        doc["custody"]["current"]["epoch"] = 6
    assert targets(data) == ["C"] * 3
