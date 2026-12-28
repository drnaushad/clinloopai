from copy import deepcopy
import pytest
from publication.fragments.test_fragments import dev
from .run import packet, proofs, digest
from .policy import review


def example(mode=""):
    a, o, k, _ = dev(mode)
    full = o["replacement"][0]["rows"]
    observed = a[0]["rows"]
    pairs = [(x, y) for x in observed for y in full if x["key"] == y["key"] and x != y]
    return packet(
        (a[0]["c"], full, observed, full, full[::-1], [], pairs, pairs, pairs), "en"
    )


def test_recovery():
    a, o, k, r = example()
    assert len(r) == 2
    for order in (r, r[::-1]):
        first, b = review(a, o, roots=order, **k)
        assert not proofs(first) and len(proofs(b)) == 2
        assert b["flagged"] and not b["clinical_use"]


@pytest.mark.parametrize(
    "mode", ["late", "missing", "swapped", "date", "repeat", "stale", "unavailable"]
)
def test_block(mode):
    a, o, k, r = example(mode)
    u, v, w = r[1]
    if mode == "missing":
        w = None
    if mode == "swapped":
        w = r[0][2]
    if mode == "date":
        v = r[0][1]
    if mode == "repeat":
        u, v, w = r[0]
    if mode == "stale":
        doc = deepcopy(w(digest(a[0]["c"])))
        w = lambda _: dict(doc, binding="old")
    if mode == "unavailable":

        def w(_):
            raise OSError()

    first, b = review(a, o, roots=[r[0], (u, v, w)], **k)
    assert first == b and not proofs(b)


@pytest.mark.parametrize(
    "field", ["role", "wrong_hash", "duplicate", "extra", "swap_pair"]
)
def test_tamper(field):
    a, o, k, r = example()
    u, v, w = r[1]
    scope = digest(a[0]["c"])
    doc = deepcopy(w(scope))
    if field == "role":
        doc["role"] = "availability-audit-v1"
    if field == "wrong_hash":
        doc["decisions"][0][2] = "f" * 64
    if field == "duplicate":
        doc["decisions"] *= 2
    if field == "extra":
        doc["grant"] = True
    if field == "swap_pair":
        doc["decisions"] = r[0][2](scope)["decisions"]
    first, b = review(a, o, roots=[r[0], (u, v, lambda _: doc)], **k)
    assert first == b and not proofs(b)


def test_snapshot():
    a, o, k, r = example()
    calls = []

    def provider(s):
        calls.append(s)
        return r[1][0](s) if len(calls) == 1 else None

    second = (provider, *r[1][1:])
    _, b = review(a, o, roots=[r[0], second], **k)
    assert len(calls) == 1 and len(proofs(b)) == 2
    assert len(b["branches"]["roots"]) == 2
    assert review(a, o, roots=[*r, r[1]], **k)[1]["paths"] == []
    with pytest.raises(ValueError):
        review(a, o, roots=r * 9, **k)
