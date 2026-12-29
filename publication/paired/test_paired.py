from publication.branches.test_branches import example
from .run import digest, proofs, experiment
import pytest


def setup():
    a, o, k, r = example()
    s = digest(a[0]["c"])
    docs = {u(s)["decisions"][0][1]: j(s) for u, d, j in r}
    return a, o, k, [(u, d, None) for u, d, j in r], docs


def test_joint():
    a, o, k, r, docs = setup()
    ans = experiment(a, o, k, r, lambda s, h, t: docs[h])
    assert not proofs(ans["graph1"][0])
    assert len(proofs(ans["graph2"][0])) == 2
    assert len(ans["graph2"][1]) == 2


from copy import deepcopy
from publication.branches.run import packet


@pytest.mark.parametrize(
    "mode",
    [
        "none",
        "network",
        "wrong",
        "stale",
        "cross",
        "corrupt",
        "role",
        "extra",
        "repeat",
    ],
)
def test_partial(mode):
    a, o, k, r, docs = setup()
    keys = list(docs)

    def lookup(s, h, t):
        if h == keys[0]:
            return docs[h]
        if mode == "none":
            return None
        if mode == "network":
            raise OSError()
        if mode == "cross":
            return docs[keys[0]]
        doc = deepcopy(docs[h])
        if mode == "wrong":
            doc["decisions"][0][2] = "y"
        if mode == "stale":
            doc["binding"] = "different"
        if mode == "corrupt":
            return []
        if mode == "role":
            doc["role"] = "availability-audit-v1"
        if mode == "extra":
            doc["receipt"] = True
        if mode == "repeat":
            doc["decisions"] *= 2
        return doc

    result = experiment(a, o, k, r, lookup)
    b, requests = result["graph2"]
    assert not proofs(b) and b["flagged"] and not b["clinical_use"]
    assert len(requests) == 2 and sum(bool(x["response"]) for x in requests) == 1


def test_budget():
    a, o, k, r, docs = setup()
    with pytest.raises(ValueError):
        experiment(a, o, k, r * 9, lambda *_: None)
    seen = []

    def answer(s, h, t):
        seen.append(h)
        return docs[h]

    result = experiment(a, o, k, r, answer)
    assert len(seen) == 2 and len(set(seen)) == 2
    assert (
        result["graph2"][0]["paths"]
        == experiment(a, o, k, r[::-1], answer)["graph2"][0]["paths"]
    )


def independent(triple=False):
    a, o, k, r, docs = setup()
    c = dict(a[0]["c"], targets=["A", "B"])
    full = deepcopy(o["replacement"][0]["rows"])
    for x in full:
        if x["chain"] == "A":
            x["target"] = "B"
    full.extend(
        dict(
            x,
            key="C" + x["key"][1:],
            chain="C",
            parent=["C" + x["parent"][0][1:], 7] if x["parent"] else None,
        )
        for x in full[3:6]
    )
    pairs = [
        (dict(y, v=2, day=39, known=47), y) for y in full if y["kind"] == "reported"
    ]
    seen = [x for x in full if x["kind"] != "reported"] + [x for x, y in pairs]
    a, o, k, r = packet(
        (c, full, seen, full, full[::-1], [], pairs, pairs, pairs), "ko"
    )
    docs = {digest(x): root[2](digest(c)) for (x, y), root in zip(pairs, r)}
    roots = [(u, v, None if triple or i < 2 else j) for i, (u, v, j) in enumerate(r)]
    return a, o, k, roots, lambda s, h, t: docs[h]


def test_identity():
    result = experiment(*independent())
    assert (
        len(proofs(result["fifo1"][0])) == 1 and len(proofs(result["graph1"][0])) == 2
    )
    assert len(proofs(result["graph2"][0])) == 3
    assert {t for t, p in proofs(result["graph2"][0])} == {"A", "B"}


def test_three_way():
    a, o, k, r, reply = independent(True)
    result = experiment(a, o, k, r, reply)
    assert len(result["graph2"][1]) == 1
    assert {t for t, p in proofs(result["graph2"][0])} == {"B"}
    result = experiment(a, o, k, [r[1], r[2], r[0]], reply)
    assert {t for t, p in proofs(result["fifo2"][0])} == {"A"}
    assert {t for t, p in proofs(result["graph2"][0])} == {"B"}


def test_chronology():
    a, o, k, r = example("late")
    a1, a2 = r
    b = experiment(a, o, k, [(*a1[:2], None), a2], lambda s, h, t: a1[2](s))
    assert b["graph2"][1] == [] and not proofs(b["graph2"][0])
