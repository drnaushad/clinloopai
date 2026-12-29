from publication.paired.test_paired import independent, proofs
from .policy import experiment


def test_tradeoff():
    a, o, k, r, reply = independent(True)
    arms = experiment(a, o, k, [r[1], r[2], r[0]], reply)
    old = [proofs(arms[x][0]) for x in ("graph2", "fifo2")]
    assert not old[0] & old[1] and all(old)
    assert proofs(arms["graph3"][0]) == old[0] | old[1]
    assert len(arms["graph3"][1]) == 3
