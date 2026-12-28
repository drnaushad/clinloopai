import pytest
from copy import deepcopy
from publication.mixed.test_mixed import example
from .run import prepare, proofs
from .policy import reconcile


def dev(mode=""):
    c = example()[0][0]["c"]
    c = dict(c, targets=["A"])
    full = []
    for k in "AB":
        for i, stage in enumerate(("performed", "reported", "reviewed")):
            full.append(
                dict(
                    patient=c["patient"],
                    site=c["site"],
                    episode=c["episode"],
                    action=c["action"],
                    key=k + str(i),
                    target="A",
                    chain=k,
                    v=7,
                    day=12 + 30 * i,
                    known=16 + 30 * i,
                    kind=stage,
                    valid=True,
                    parent=[k + str(i - 1), 7] if i else None,
                )
            )
    pairs = [
        (dict(y, v=3, day=40, known=78 if mode == "late" and y == full[4] else 49), y)
        for y in full[1::3]
    ]
    seen = [x for x in full if x["kind"] != "reported"] + [x for x, y in pairs]
    data = c, full, seen, full, full[::-1], [], pairs, pairs
    a, o, k = prepare(*data, pairs[:1], "en")
    f = prepare(*data, pairs[1:], "en")[2]["joint"]
    return a, o, k, f


def test_split():
    a, o, k, f = dev()
    first, b = reconcile(a, o, [f], **k)
    assert not proofs(first) and len(proofs(b)) == 2
    assert b["flagged"] and not b["clinical_use"]
    assert reconcile(a, o, [k["joint"]], **dict(k, joint=f))[1]["paths"] == b["paths"]


@pytest.mark.parametrize(
    "mode",
    [
        "late",
        "duplicate",
        "swapped",
        "role",
        "stale",
        "wrong_action",
        "broken",
        "extra",
        "overflow",
        "provider",
        "missing",
        "foreign",
        "too_many",
        "bad_date",
        "bad_retry",
    ],
)
def test_refuse(mode):
    a, o, k, f = dev(mode)
    from .run import digest

    doc = deepcopy(f(digest(a[0]["c"])))
    item = doc["decisions"][0]
    if mode == "duplicate":
        doc["decisions"].append(item)
    if mode == "swapped":
        item[1:] = item[1:][::-1]
    if mode == "role":
        doc["role"] = "independent-event-day-v1"
    if mode == "stale":
        doc["binding"] = "0" * 64
    if mode == "wrong_action":
        item[0] = "availability"
    if mode == "broken":
        item.pop()
    if mode == "extra":
        doc["unchecked"] = True
    if mode == "overflow":
        doc["decisions"] *= 257
    if mode == "foreign":
        item[1] = "a" * 64
    if mode == "bad_date":
        k["dates"] = lambda _: None
    if mode == "bad_retry":
        k["issuer"] = lambda _: None

    def get(_):
        if mode == "provider":
            raise OSError()
        return doc

    extra = [] if mode == "missing" else [get] * (16 if mode == "too_many" else 1)
    first, b = reconcile(a, o, extra, **k)
    assert first == b and not proofs(b) and not b["clinical_use"]


def test_pin():
    a, o, k, f = dev()
    seen = []

    def once(s):
        seen.append(s)
        return f(s) if len(seen) == 1 else None

    first, b = reconcile(a, o, [once], **k)
    assert len(seen) == 1 and len(b["fragments"]["sources"]) == 2
    assert reconcile(a, o, [k["joint"], f], **k) == (first, first)
    assert reconcile(a, o, [f, f], **k) == (first, first)


def test_duplicate_rejected_before_projection(monkeypatch):
    from . import policy

    a, o, k, f = dev()
    calls = []
    orig = policy.evaluate_packet

    def observe(*args, **kw):
        calls.append(1)
        return orig(*args, **kw)

    monkeypatch.setattr(policy, "evaluate_packet", observe)
    first, second = reconcile(a, o, [f, f], **k)
    assert first == second and len(calls) == 1
