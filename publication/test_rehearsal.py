import json
import pytest
from . import triage as q, rehearsal as r


def test_frozen_replay():
    expected = q.load("publication/rehearsal.json")
    observed = r.run()
    assert json.loads(json.dumps(observed)) == expected
    for name, count in [("study", 10), ("experiments_collab", 9)]:
        rows = observed["audit"]["replay"][name]
        assert sum(x["raw"] for x in rows if x["negative"]) == count
        assert all(not x["unmatched"] for x in rows)
        assert all(x["reason"] == "context" for x in rows if x["negative"] and x["raw"])


def test_mixed_scope(monkeypatch):
    def forbidden(*args):
        pytest.fail("unsafe preflight")

    monkeypatch.setattr(q, "graph", forbidden)
    for en, ko, n in q.load("publication/scope_cases.json"):
        for text in [en, ko]:
            assert q.referral_review(text) == (
                {("specialist_referral", n)} if n else set()
            )
            assert q.project({"text": text}) == ([], "context")
            assert not q.referral_review(text + "\nCancelled.")


@pytest.mark.parametrize(
    "fault", ["duplicate", "abstain", "wrong_source", "wrong_patient", "wrong_span"]
)
def test_linkage(monkeypatch, fault):
    rows = q.load("publication/rehearsal.json")["audit"]["replay"]["study"]
    doc = next(d for d, row in zip(q.load("study/docs.json"), rows) if row["links"])
    g = q.graph(doc)
    assert q.project(doc)[0]
    if fault == "duplicate":
        g["detector"] *= 2
    if fault == "wrong_patient":
        g["patient"] = "other"
    if fault == "abstain":
        for row in g["detector"]:
            row["abstain"] = True
    for e in g["edges"]:
        if fault == "wrong_source":
            e["source"] = "different"
        if fault == "wrong_span":
            e["evidence"] = "unrelated"
    monkeypatch.setattr(q, "graph", lambda _: g)
    assert not q.project(doc)[0]


@pytest.mark.parametrize("incident", sorted(r.INCIDENTS))
def test_stop(incident):
    ok = dict(dict.fromkeys(r.INCIDENTS | r.FLOW, 0), seq=1, eligible=2, paired=2)
    assert not r.monitor([ok])["stop"]
    for bad in (
        dict(ok, **{incident: 1}),
        dict(ok, paired=1),
        dict(ok, paired=True),
        dict(ok, seq=3),
        dict(ok, paired=1, failed=1),
        {},
        None,
    ):
        state = r.monitor([bad, dict(ok, seq=2)])
        assert (
            state["stop"]
            and not state["restart_authorized"]
            and not state["clinical_use"]
        )
    assert r.monitor([])["stop"]
