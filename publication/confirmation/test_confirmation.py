from copy import deepcopy
import pytest
from .run import cases, setup as build_inputs, digest, proofs, render, register, confirm
from publication.upstream.policy import seal

samples = {
    i[1]: (c, full, seen, labels)
    for i, c, full, seen, labels, _ in cases()
    if i[2:] == [0, 1, 1, 0]
}


def fixture(name="two_older"):
    c, full, seen, labels = deepcopy(samples[name])
    p, log, custody = build_inputs(c, full, seen)
    ref = register(c, full, 3)
    archive = {digest(r): r for r in full}

    def read(**opts):
        kw = dict(registry=lambda _: ref, custody=custody, fetch=archive.get)
        kw.update(opts)
        return confirm(p, [render(r, "ko") for r in seen], "ko", log, **kw)

    return read, p, log, ref, archive, labels


@pytest.mark.parametrize(
    "bad", ["missing", "stale", "role", "patient", "broken", "replay"]
)
def test_unconfirmed(bad):
    read, p, log, ref, archive, labels = fixture("intact")
    if bad == "stale":
        ref["epoch"] = 2
    if bad == "role":
        ref["role"] = "journal"
    if bad == "patient":
        ref["manifest"]["context"] = digest(dict(p["c"], patient="other"))
    if bad == "broken":
        ref["manifest"]["keys"]["orphan"] = ["x"]
    if bad == "replay":
        ref["manifest"]["keys"]["Z-1"] *= 2
    out = read(registry=None) if bad == "missing" else read()
    assert out["state"] == "unconfirmed" and not out["paths"] and out["deferred"]


@pytest.mark.parametrize(
    "failure", ["truncated", "absent", "pin", "rollback", "tampered"]
)
def test_prior_veto(failure):
    read, p, log, ref, archive, _ = fixture()
    opts = {}
    if failure == "absent":
        opts["custody"] = None
    if failure == "pin":
        p["pins"]["journal"] = "0" * 64
    if failure == "truncated":
        log.pop()
    if failure == "tampered":
        log[0][1] = "changed"
    if failure == "rollback":
        _, _, custody = build_inputs(p["c"], list(archive.values()), p["rows"])
        rec = custody(digest(p["c"]))
        rec["prior"]["head"] = "0" * 64
        opts["custody"] = lambda _: rec
    assert read(**opts)["state"] == "hold"


def test_transport_veto():
    read, p, log, ref, archive, labels = fixture()
    p["ledger"] = seal(
        p["c"], [r for r in p["rows"] if r["key"] != "X-0"], "journal", 3
    )
    p["pins"]["journal"] = digest(p["ledger"])
    ans = read()
    assert (
        proofs(ans) == labels[2]
        and "X-0" in ans["excluded"]
        and "X-0" not in ans["restored"]
    )


def test_all_history_required():
    read, p, log, ref, archive, labels = fixture()
    before = deepcopy((p, log, ref, archive))

    def offline(h):
        raise OSError()

    for fetch in (None, offline, lambda h: dict(archive[h], patient="other")):
        assert proofs(read(fetch=fetch)) == labels[2]
    missing = set(archive) - {digest(r) for r in p["rows"]}
    assert len(missing) == 3
    for m in missing:
        assert proofs(read(fetch=lambda h: None if h == m else archive[h])) == labels[2]
    ok = read()
    assert proofs(ok) == labels[0] and ok["flagged"] and len(ok["restored"]) == 2
    assert before == (p, log, ref, archive)


@pytest.mark.parametrize(
    "family",
    [
        "old_and_void",
        "withdrawn",
        "collision",
        "unversioned",
        "extra_collision",
        "missing",
        "lost_same_revision_valid_conflict",
    ],
)
def test_no_resurrection(family):
    read, p, log, ref, archive, labels = fixture(family)
    ans = read()
    assert ans["excluded"] and proofs(ans) == labels[2] and len(proofs(ans)) == 2


def test_shared_blind_spot():
    c, full, seen, labels = samples["withdrawn"]
    p, log, custody = build_inputs(c, seen, seen)

    def check(source):
        return confirm(
            p,
            [render(r, "en") for r in seen],
            "en",
            log,
            custody=custody,
            registry=lambda _: register(c, source, 3),
        )

    assert proofs(check(seen)) - labels[0]
    assert proofs(check(full)) == labels[0]
