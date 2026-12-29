from publication.paired.test_paired import independent, proofs
from .policy import experiment


def test_tradeoff():
    a, o, k, r, reply = independent(True)
    arms = experiment(a, o, k, [r[1], r[2], r[0]], reply)
    old = [proofs(arms[x][0]) for x in ("graph2", "fifo2")]
    assert not old[0] & old[1] and all(old)
    assert proofs(arms["graph3"][0]) == old[0] | old[1]
    assert len(arms["graph3"][1]) == 3


import pytest
from .policy import digest
from publication.branches.run import packet
from publication.branches.test_branches import example


def component(size=3):
    a, o, k, r = example()
    c = a[0]["c"]
    full = []
    for chain in "ABCDE"[:size]:
        full.extend(
            dict(
                z,
                key=chain + z["key"][1:],
                chain=chain,
                parent=[chain + z["parent"][0][1:], 7] if z["parent"] else None,
            )
            for z in o["replacement"][0]["rows"][:3]
        )
    pairs = [
        (dict(y, v=3, day=40, known=49), y) for y in full if y["kind"] == "reported"
    ]
    seen = [x for x in full if x["kind"] != "reported"] + [x for x, y in pairs]
    a, o, k, r = packet(
        (c, full, seen, full, full[::-1], [], pairs, pairs, pairs), "ko"
    )
    docs = {digest(x): root[2](digest(c)) for (x, y), root in zip(pairs, r)}
    return a, o, k, [(u, d, None) for u, d, j in r], docs


@pytest.mark.parametrize(
    "mode",
    [
        "absent",
        "role",
        "wrong_parent",
        "swap",
        "duplicate",
        "provider",
        "invalid",
        "wrong_type",
    ],
)
def test_incomplete(mode):
    a, o, k, r, docs = component()
    first, _, last = docs

    def respond(s, h, t):
        if h != last:
            return docs[h]
        if mode == "absent":
            return None
        if mode == "provider":
            raise OSError()
        if mode == "invalid":
            return []
        if mode == "swap":
            return docs[first]
        if mode == "wrong_type":
            return dict(docs[h], decisions=[["availability", h, t]])
        if mode == "role":
            return dict(docs[h], role="availability-audit-v1")
        if mode == "duplicate":
            return dict(docs[h], decisions=docs[h]["decisions"] * 2)
        return dict(docs[h], binding="wrong")

    b, requests = experiment(a, o, k, r, respond)["graph3"]
    assert not proofs(b) and b["flagged"] and not b["clinical_use"]
    assert len(requests) == 3 and sum(bool(t["response"]) for t in requests) == 2


def test_complete():
    a, o, k, r, docs = component()
    seen = []

    def answer(s, h, t):
        seen.append(h)
        return docs[h]

    results = experiment(a, o, k, r, answer)
    assert len(seen) == 3 and len(set(seen)) == 3
    assert len(proofs(results["graph3"][0])) == 3
    assert len(proofs(results["graph2"][0])) == 0
    assert not results["graph3"][0]["budget_conflict"]
    assert proofs(experiment(a, o, k, r[::-1], answer)["graph3"][0]) == proofs(
        results["graph3"][0]
    )


def test_limit():
    a, o, k, r, docs = component(4)
    b, requests = experiment(a, o, k, r, lambda s, h, t: docs[h])["graph3"]
    assert b["budget_conflict"] and not proofs(b) and not requests


def test_late():
    a, o, k, r = example("late")
    result = experiment(a, o, k, [(*r[0][:2], None), r[1]], lambda s, h, t: r[0][2](s))
    assert not proofs(result["graph3"][0]) and not result["graph3"][1]
