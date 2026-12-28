"""Development counterexamples independent of the frozen cases."""

from copy import deepcopy
import pytest
from .policy import compare, partition, digest, bind, binding
from .run import fixture, proofs, evaluate


def example(link="", lang="en"):
    s = dict(site=4, patient="Fiction-하나", episode="VisitB", action="echo")
    c = dict(s, start=1, cutoff=90, targets=["A", "B", "C"])

    def group(name):
        return [
            dict(
                s,
                key=name + str(i),
                target=name,
                chain="group" + name,
                v=3,
                day=10 * i + 2,
                known=10 * i + 4,
                kind=kind,
                parent=[name + str(i - 1), 3] if i else None,
                valid=True,
            )
            for i, kind in enumerate(("performed", "reported", "reviewed"))
        ]

    full = group("A") + group("B") + group("C")
    if link == "premature":
        for event in full:
            event["day"] = event["day"] // 10 + 2
            event["known"] = event["day"] + 2
    void = dict(full[1], valid=False, v=4)
    if link == "chain":
        void["chain"] = "groupB"
    if link == "parent":
        void["parent"] = ["B0", 3]
    if link == "target":
        void["target"] = "B"
    seen = [x for x in full if x["key"] != "B1"] + [void]
    q = full.copy()
    if link == "partial":
        q.remove(full[4])
    return fixture(c, full, seen, q, full[::-1], [], lang)


def apply(data):
    a, o, k = data
    return compare(a, o, **k)


def targets(x):
    return {t for t, p in proofs(x)}


def test_disjoint():
    data = example()
    before = deepcopy((data[0], data[1]["replacement"], data[2]["retry"]))
    base, out = apply(data)
    assert targets(base) == {"C"} and targets(out) == {"B", "C"}
    assert out["flagged"] and out["excluded"] == ["A1"] and not out["clinical_use"]
    assert out["receipt"]["restored"] == ["B1"]
    assert apply(data) == apply(example(lang="ko")) == (base, out)
    assert before == (data[0], data[1]["replacement"], data[2]["retry"])
    p = data[0][0]
    # Two truth worlds with the same visible packet. Recovery holds in both.
    full = data[1]["replacement"][0]["rows"]
    assert proofs(out) == evaluate(p["c"], full + [p["rows"][-1]])
    assert proofs(out) < evaluate(p["c"], full)


@pytest.mark.parametrize("link", ["chain", "parent", "target", "partial"])
def test_no_bridge(link):
    old, new = apply(example(link))
    assert old == new and targets(new) == {"C"}


def test_transitive():
    rows = [
        dict(key="k1", target="x", parent=None, chain="a"),
        dict(key="k2", target="y", chain="a", parent=None),
        dict(key="k3", target="y", chain="b", parent=["k4", 1]),
    ]
    assert partition(rows, {"k1"}) == {"k1", "k2", "k3", "k4"}


@pytest.mark.parametrize(
    "fault",
    [
        "first_notice",
        "retry_notice",
        "receipt",
        "authority",
        "register",
        "rollback",
        "journal",
        "epoch",
        "scope",
        "role",
        "provider",
        "issuer",
        "bad_log",
        "missing_pin",
    ],
)
def test_reject(fault):
    data = example()
    args, opts, kw = data
    p, _, _, log = args
    q, first = opts["replacement"]
    r, text = kw["retry"]
    key = digest(p["c"])
    rec = kw["issuer"](key)
    prior = opts["authority"](key)

    def offline(_):
        raise OSError()

    if fault == "first_notice":
        first[1] += " "
    if fault == "retry_notice":
        text[2] += " "
    if fault == "receipt":
        rec["binding"] = "0" * 64
    if fault == "authority":
        prior["binding"] = "0" * 64
    if fault == "register":
        rec["register"]["manifest"]["keys"].pop("B1")
    if fault == "rollback":
        rec["custody"]["prior"] = prior["custody"]["prior"]
    if fault == "journal":
        q["pins"]["journal"] = "0" * 64
    if fault == "epoch":
        r["epoch"] = 4
    if fault == "scope":
        r["c"] = dict(r["c"], site=7)
    if fault == "role":
        rec["role"] = "independent-reissue-v1"
    if fault == "provider":
        opts["authority"] = offline
    if fault == "issuer":
        kw["issuer"] = None
    if fault == "bad_log":
        log.pop()
    if fault == "missing_pin":
        opts["custody"] = None
    if fault != "receipt":
        rec["binding"] = bind(p, q, r, log)
    if fault != "authority":
        prior["binding"] = binding(p, q, log)
    old, new = apply(data)
    assert old == new and "B" not in targets(new)


def test_single_read():
    args, opts, kw = example()
    counts = {}

    def once(k, fn):
        def read(scope):
            assert k not in counts
            counts[k] = 1
            return fn(scope)

        return read

    for k in ("custody", "authority", "registry"):
        opts[k] = once(k, opts[k])
    kw["issuer"] = once("issuer", kw["issuer"])
    assert targets(compare(args, opts, **kw)[1]) == {"B", "C"} and len(counts) == 4


def test_timing_blocks_premature_review():
    old, new = apply(example("premature"))
    assert old == new and not new["paths"]
