from publication.branches.test_branches import example
from .policy import compare, digest
from .run import proofs


def dev():
    a, o, k, r = example()
    scope = digest(a[0]["c"])
    doc = r[1][2](scope)
    r[1] = (*r[1][:2], None)
    return a, o, k, r, doc


def test_reassessment():
    a, o, k, r, doc = dev()
    base, f, p = compare(a, o, k, r, lambda *_: doc)
    assert not proofs(base) and len(proofs(p[0])) == 2 and f == p
    assert p[0]["flagged"] and not p[0]["clinical_use"]


import pytest
from copy import deepcopy
from publication.branches.run import packet


@pytest.mark.parametrize(
    "case",
    [
        "stale",
        "role",
        "exception",
        "absent",
        "reversed",
        "duplicate",
        "extra",
        "forged",
    ],
)
def test_reject(case):
    a, o, k, r, doc = dev()
    doc = deepcopy(doc)
    if case == "stale":
        doc["binding"] = "0" * 64
    if case == "role":
        doc["role"] = "availability-audit-v1"
    if case == "reversed":
        doc["decisions"][0][1:] = doc["decisions"][0][1:][::-1]
    if case == "duplicate":
        doc["decisions"] *= 2
    if case == "extra":
        doc["state"] = "approved"
    if case == "forged":
        doc["decisions"][0][2] = "bad"

    def respond(*args):
        if case == "absent":
            return None
        if case == "exception":
            raise RuntimeError()
        return doc

    base, f, p = compare(a, o, k, r, respond)
    assert p[0] == f[0] == base and not proofs(base)
    assert p[1] and not base["clinical_use"]


def test_connected_skip():
    a, o, k, r, doc = dev()
    r[0] = (*r[0][:2], None)
    base, f, p = compare(a, o, k, r, lambda *_: None)
    assert p == (base, None) and f[1] and not proofs(base)


def test_wrong_timeline():
    a, o, k, r, doc = dev()
    from publication.branches.test_branches import example

    a, o, k, r = example("late")
    r[1] = (*r[1][:2], None)
    base, f, p = compare(a, o, k, r, lambda *_: None)
    assert p == (base, None) and f[1] and not proofs(base)


def test_prioritize_target():
    # A has an unchanged parallel proof. B still has no verified support.
    a, o, k, r, doc = dev()
    full = deepcopy(o["replacement"][0]["rows"])
    c = dict(a[0]["c"], targets=["A", "B"])
    for z in full:
        if z["chain"] == "B":
            z["target"] = "B"
    full.extend(
        [
            dict(
                z,
                key="C" + z["key"][1:],
                chain="C",
                parent=["C" + z["parent"][0][1:], 7] if z["parent"] else None,
            )
            for z in full[:3]
        ]
    )
    pairs = [
        (dict(y, v=3, day=40, known=49), y) for y in full[:6] if y["kind"] == "reported"
    ]
    seen = [z for z in full if z not in [y for x, y in pairs]] + [x for x, y in pairs]
    args, opts, kw, roots = packet(
        (c, full, seen, full, full[::-1], [], pairs, pairs, pairs), "ko"
    )
    missing = [(*root[:2], None) for root in roots]
    docs = {digest(x): root[2](digest(c)) for (x, y), root in zip(pairs, roots)}
    base, f, p = compare(args, opts, kw, missing, lambda s, h, t: docs[h])
    assert {t for t, _ in proofs(f[0])} == {"A"}
    assert {t for t, _ in proofs(p[0])} == {"A", "B"}
    assert proofs(base) <= proofs(p[0])


def test_pinned():
    a, o, k, r, doc = dev()
    called = []

    def once(*args):
        called.append(args)
        return doc

    base, f, p = compare(a, o, k, r, once)
    assert len(called) == 1 and f == p
    with pytest.raises(ValueError):
        compare(a, o, k, r * 9, once)
