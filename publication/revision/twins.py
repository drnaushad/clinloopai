"""Post-lock safety analysis only. No candidate or reference changes."""

from collections import Counter
import json
from .run import historical, cases, evaluate, digest, fixture, reconcile, proofs


def challenge(stream):
    tally = Counter()
    for i, c, full, seen, q, r, decisions, labels in stream:
        if i[1] not in ("future_void", "later_withdrawal"):
            continue
        additions = [x for x in seen if x not in full]
        assert len(additions) == 1
        withdrawal = additions[0]
        head = next(x for x in full if x["key"] == withdrawal["key"])
        assert not withdrawal["valid"] and withdrawal["v"] > head["v"]
        # Keep all feeds fixed. The possible correction is real only in world B.
        a = evaluate(c, full)
        b = evaluate(c, full + additions)
        assert len(a - b) == 1 and a == labels[0]
        for lang in ("en", "ko"):
            args, opts, kw = fixture(c, full, seen, q, r, [], lang)
            out = reconcile(args, opts, **kw)
            # Even a misissued disposition for a later version must fail.
            for kind in ("artifact", "superseded"):
                _, _, hostile = fixture(
                    c, full, seen, q, r, [(kind, withdrawal, head)], lang
                )
                assert reconcile(args, opts, **hostile) == out
            assert proofs(out) == b
        tally.update(
            world_pairs=1,
            withheld_if_artifact=len(a - b),
            unsafe_if_forced=len(a - b),
            new_target_if_forced=len({t for t, p in a} - {t for t, p in b}),
            accepted_despite_later_withdrawal=len(proofs(out) - b),
        )
    return tally


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result = dict(historical=challenge(historical()), fresh=challenge(cases()))
    assert (
        result["historical"]["world_pairs"] == 384
        and result["fresh"]["world_pairs"] == 480
    )
    print(json.dumps(result, sort_keys=True))
