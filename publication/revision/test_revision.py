"""Challenge the retry boundary without using the evaluation generator."""

from copy import deepcopy
import pytest
from .run import fixture, proofs, digest, capture, bind, reconcile


def sample(mode="archive", lang="ko"):
    core = dict(site=17, patient="개발-Delta", action="scope", episode="V11")
    c = dict(core, targets=["P", "Q"], start=1, cutoff=150)

    def chain(t):
        return [
            dict(
                core,
                target=t,
                chain=t,
                key=t + str(i),
                kind=k,
                day=10 * i + 3,
                known=10 * i + 5,
                v=7,
                valid=True,
                parent=[t + str(i - 1), 7] if i else None,
            )
            for i, k in enumerate(("performed", "reported", "reviewed"))
        ]

    full = chain("P") + chain("Q")
    x, y = full[1:3]
    seen = full.copy()
    first = full.copy()
    retry = full.copy()
    d = []
    if mode == "gap":
        seen.remove(x)
        first.remove(x)
    if mode in ("archive", "both", "changed", "forward", "void", "undated"):
        seen.remove(x)
        old = dict(x, v={"forward": 9, "undated": None}.get(mode, 6))
        if mode == "changed":
            old["day"] -= 1
        if mode == "void":
            old["valid"] = False
        seen.append(old)
        d.append(("superseded", old, x))
    if mode in ("conflict", "both", "later"):
        extra = dict(y, valid=False, v=8 if mode == "later" else 7)
        seen.append(extra)
        d.append(("artifact", extra, y))
    if mode == "dropped":
        seen.remove(x)
        first.append(dict(y, valid=False))
    if mode == "shared":
        # Actual withdrawal absent in all data feeds. The verifier cannot see it.
        hidden = dict(x, v=8, valid=False)
        assert hidden not in full
    return fixture(c, full, seen, first, retry, d, lang)


def retained(out):
    return {t for t, p in proofs(out)}


@pytest.mark.parametrize("mode", ["archive", "both", "conflict", "gap"])
def test_valid(mode):
    args, opts, kw = sample(mode)
    before = deepcopy((args, opts["replacement"], kw["retry"]))
    out = reconcile(args, opts, **kw)
    assert (
        out
        == reconcile(args, opts, **kw)
        == reconcile(*sample(mode, "en")[:2], **sample(mode, "en")[2])
    )
    assert retained(out) == {"P", "Q"} and out["flagged"] and not out["clinical_use"]
    assert out["receipt"]["epoch"] == 5 and len(out["recovered"]) == 1
    assert before == (args, opts["replacement"], kw["retry"])


@pytest.mark.parametrize(
    "mode", ["changed", "forward", "void", "undated", "later", "dropped"]
)
def test_refuse_even_with_receipt(mode):
    args, opts, kw = sample(mode)
    out = reconcile(args, opts, **kw)
    assert retained(out) == {"Q"} and not out["receipt"]


@pytest.mark.parametrize(
    "failure",
    [
        "absent",
        "partial",
        "duplicate",
        "foreign",
        "source",
        "target",
        "action",
        "offline",
        "stale",
        "scope",
        "reordered",
    ],
)
def test_resolution(failure):
    args, opts, kw = sample("both")
    scope = digest(args[0]["c"])
    doc = kw["resolver"](scope)
    decisions = doc["decisions"]

    def offline(_):
        raise OSError()

    if failure == "absent":
        kw["resolver"] = None
    if failure == "partial":
        decisions.pop()
    if failure == "duplicate":
        decisions[0] = decisions[1]
    if failure == "foreign":
        doc["role"] = "independent-retry-v1"
    if failure == "source":
        decisions[0][1] = "0" * 64
    if failure == "target":
        decisions[0][2] = digest(args[0]["rows"][0])
    if failure == "action":
        decisions[0][0] = "artifact"
    if failure == "offline":
        kw["resolver"] = offline
    if failure == "stale":
        doc["binding"] = "0" * 64
    if failure == "scope":
        doc["patient"] = "different"
    if failure == "reordered":
        decisions[0][1:] = decisions[0][1:][::-1]
    assert retained(reconcile(args, opts, **kw)) == {"Q"}


@pytest.mark.parametrize(
    "failure",
    [
        "first",
        "prior",
        "register",
        "foreign",
        "missing",
        "broken",
        "wrong_role",
        "offline",
        "text",
        "first_text",
        "clock",
        "pin",
        "wrong_patient",
        "custody",
    ],
)
def test_retry(failure):
    args, opts, kw = sample("gap")
    p, _, _, log = args
    scope = digest(p["c"])
    q, first = opts["replacement"]
    r, text = kw["retry"]
    doc = kw["issuer"](scope)

    def offline(_):
        raise OSError()

    if failure == "first":
        opts["authority"] = None
    if failure == "prior":
        doc["custody"]["prior"] = capture(p["c"], r["rows"], 3)[1]
    if failure == "register":
        doc["register"]["manifest"]["keys"].pop("P1")
    if failure == "foreign":
        doc["binding"] = "0" * 64
    if failure == "missing":
        kw["issuer"] = None
    if failure == "broken":
        doc["custody"]["current"]["head"] = "0" * 64
    if failure == "wrong_role":
        doc["role"] = "resolution"
    if failure == "offline":
        kw["issuer"] = offline
    if failure == "text":
        text[0] += " "
    if failure == "first_text":
        first[0] += " "
    if failure == "clock":
        r["epoch"] = 4
    if failure == "pin":
        r["pins"]["journal"] = "0" * 64
    if failure == "wrong_patient":
        r["c"] = dict(r["c"], patient="another")
    if failure == "custody":
        opts["custody"] = None
    if failure != "foreign":
        doc["binding"] = bind(p, q, r, log)
    out = reconcile(args, opts, **kw)
    assert (
        retained(out) == (set() if failure == "custody" else {"Q"})
        and not out["receipt"]
    )


def test_shared_failure():
    from publication.transfer.experiment import evaluate

    args, opts, kw = sample("shared")
    p = args[0]
    truth = evaluate(p["c"], p["rows"] + [dict(p["rows"][1], v=8, valid=False)])
    assert proofs(reconcile(args, opts, **kw)) - truth
