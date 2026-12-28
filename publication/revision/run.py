"""Exact path and target replay on paired fictional notices."""

from collections import Counter, defaultdict
from pathlib import Path
import sys, json
from publication.reissue.run import (
    inputs,
    verify,
    capture,
    register,
    render,
    seal,
    digest,
    evaluate,
    proofs,
    score,
)
from publication.reissue.cases import cases as previous
from .cases import cases
from .policy import bind, reconcile


def historical():
    with (Path(__file__).parents[1] / "reissue/evidence/fresh.jsonl").open() as f:
        for line, (i, c, full, seen, q, disp, labels) in zip(
            f, previous(), strict=True
        ):
            r = json.loads(line)
            assert r["id"] == i and r["source"] == digest([c, full, seen, q, disp])
            before = proofs({"paths": r["final"]})
            assert before == labels[-1]
            if labels[0] == before:
                continue
            name = i[1]
            assert (
                name
                in (
                    "unresolved",
                    "stale_after_gap",
                    "incomplete_reissue",
                    "future_void",
                )
                and not disp
            )
            decisions = []
            if name == "unresolved":
                x = full[(i[2] + 1) % 3]
                decisions = [("artifact", dict(x, valid=False), x)]
            if name == "stale_after_gap":
                x = full[i[2]]
                decisions = [("superseded", dict(x, v=1), x)]
            yield i, c, full, seen, q, full, decisions, [
                labels[0],
                before,
                labels[0] if name == "incomplete_reissue" else before,
                before if name == "future_void" else labels[0],
            ]


def fixture(c, full, seen, q, retry, decisions, lang):
    args, opts = inputs(c, full, seen, q, [], lang)
    p, _, _, log = args
    first = opts["replacement"][0]
    r = dict(
        first,
        rows=retry,
        epoch=5,
        primary=seal(c, retry, "export", 5),
        ledger=seal(c, retry, "journal", 5),
    )
    r["pins"] = dict(export=digest(r["primary"]), journal=digest(r["ledger"]))
    anchor = bind(p, first, r, log)
    custody = dict(
        provenance="independent_pre_export",
        prior=capture(c, full, 4)[1],
        current=capture(c, full, 5)[1],
    )
    rec = dict(
        role="independent-retry-v1",
        binding=anchor,
        custody=custody,
        register=register(c, full, 5),
    )
    proof = dict(
        role="independent-resolution-v1",
        binding=anchor,
        decisions=[[kind, digest(x), digest(y)] for kind, x, y in decisions],
    )

    def scoped(v):
        return lambda s: v if s == digest(c) else None

    return (
        args,
        opts,
        dict(
            retry=(r, [render(x, lang) for x in retry]),
            issuer=scoped(rec),
            resolver=scoped(proof) if decisions else None,
        ),
    )


def run(source, out):
    totals = defaultdict(Counter)
    groups = defaultdict(Counter)
    for i, c, full, seen, q, r, d, labels in source:
        truth = labels[0]
        assert evaluate(c, full) == truth, i
        for lang in ("en", "ko"):
            args, opts, kw = fixture(c, full, seen, q, r, d, lang)
            old = verify(*args, **opts)
            retry = reconcile(args, opts, **dict(kw, resolver=None))
            final = reconcile(args, opts, **kw) if d else retry
            results = dict(baseline=old, retry=retry, verified=final)
            if lang == "en":
                first = results
            else:
                assert first == results, i
        last = set()
        for (name, ans), expected in zip(results.items(), labels[1:], strict=True):
            got = proofs(ans)
            assert (
                got == expected
                and last <= got <= truth
                and not ans["clinical_use"]
                and ans["flagged"] == old["flagged"]
            ), (i, name, got, expected)
            last = got
            counts = score(truth, got)
            totals[name].update(
                counts,
                cases=1,
                paths=len(truth),
                targets=len({t for t, p in truth}),
                flags=int(ans["flagged"]),
            )
            groups[i[1]].update(
                {
                    name + "_withheld": counts["withheld"],
                    name + "_missed": counts["missed_targets"],
                }
            )
        print(
            json.dumps(
                dict(
                    id=i,
                    source=digest([c, full, seen, q, r, d]),
                    truth=sorted(truth),
                    baseline=old["paths"],
                    retry=retry["paths"],
                    verified=final["paths"],
                    flag=final["flagged"],
                    receipt=(
                        final["receipt"] if final["state"] == "verified_retry" else None
                    ),
                    blocked=final["excluded"],
                ),
                sort_keys=True,
                separators=(",", ":"),
            ),
            file=out,
        )
    for metric in ("withheld", "missed_targets"):
        assert totals["verified"][metric] < totals["baseline"][metric]
    return dict(arms=totals, families=groups, language_differences=0)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    root = Path(sys.argv[1])
    root.mkdir()
    summary = {}
    for name, stream, n in (("historical", historical, 1536), ("fresh", cases, 8640)):
        with (root / (name + ".jsonl")).open("x") as out:
            summary[name] = run(stream(), out)
            assert summary[name]["arms"]["baseline"]["cases"] == n
    (root / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n"
    )
