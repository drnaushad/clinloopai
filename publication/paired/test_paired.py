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
