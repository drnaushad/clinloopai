"""Frozen synthetic paired evaluation with distinct information arms."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from publication.scoped.cases import cases as previous
from publication.revision.run import fixture, proofs, score, digest, evaluate, bind
from .cases import cases
from .policy import assess


def history():
    with (Path(__file__).parents[1] / "scoped/evidence/fresh.jsonl").open() as f:
        for line, (i, c, full, seen, q, r, d, e, labels) in zip(
            f, previous(), strict=True
        ):
            rec = json.loads(line)
            assert rec["id"] == i and rec["source"] == digest([c, full, seen, q, r, d])
            before = proofs({"paths": rec["additional"]})
            assert before == labels[-1]
            truth = labels[0]
            if before == truth:
                continue
            assert (
                i[1]
                in {"changed", "mixed_change", "later", "mixed_later", "mixed_retarget"}
                and not e
            )
            audit = []
            if i[1] in ("changed", "mixed_change"):
                x = next(row for row in seen if row not in full)
                audit = [(x, next(row for row in full if row["key"] == x["key"]))]
            yield i, c, full, seen, q, r, d, audit, [
                truth,
                before,
                before,
                truth if audit else before,
            ]


def experiment(c, full, seen, q, r, d, audit, lang):
    args, opts, kw = fixture(c, full, seen, q, r, d, lang)
    if audit:
        ticket = bind(args[0], opts["replacement"][0], kw["retry"][0], args[3])
        doc = dict(
            role="availability-audit-v1",
            binding=ticket,
            decisions=[["availability", digest(x), digest(y)] for x, y in audit],
        )
        kw["auditor"] = lambda scope: doc if scope == digest(c) else None
    return assess(args, opts, **kw)


def run(stream, out):
    totals = defaultdict(Counter)
    groups = defaultdict(Counter)
    names = ("prior", "component", "audit")
    for i, c, full, seen, q, r, d, audit, labels in stream:
        truth = labels[0]
        assert evaluate(c, full) == truth, i
        a = experiment(c, full, seen, q, r, d, audit, "en")
        assert a == experiment(c, full, seen, q, r, d, audit, "ko"), i
        last = set()
        for name, ans, expected in zip(names, a, labels[1:], strict=True):
            got = proofs(ans)
            assert (
                got == expected
                and last <= got <= truth
                and not ans["clinical_use"]
                and ans["flagged"] == a[0]["flagged"]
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
                    source=digest([c, full, seen, q, r, d, audit]),
                    truth=sorted(truth),
                    prior=a[0]["paths"],
                    component=a[1]["paths"],
                    audit=a[2]["paths"],
                    flag=a[0]["flagged"],
                    receipts=[z.get("component_receipt") for z in a[1:]],
                    holds=[z["excluded"] for z in a],
                ),
                sort_keys=True,
                separators=(",", ":"),
            ),
            file=out,
        )
    return dict(arms=totals, families=groups, language_differences=0)
