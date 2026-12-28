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
    if mode == "late":
        pass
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
