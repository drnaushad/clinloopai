"""Frozen synthetic paired evaluation with distinct information arms."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from publication.reconcile.cases import cases as previous
from publication.revision.run import fixture, proofs, score, digest, evaluate, bind
from .cases import cases
from .policy import read


def history():
    with (Path(__file__).parents[1] / "reconcile/evidence/fresh.jsonl").open() as f:
        for line, (i, c, full, seen, q, r, d, audit, labels) in zip(
            f, previous(), strict=True
        ):
            rec = json.loads(line)
            assert rec["id"] == i and rec["source"] == digest(
                [c, full, seen, q, r, d, audit]
            )
            before = proofs({"paths": rec["audit"]})
            assert before == labels[-1]
            truth = labels[0]
            if truth == before:
                continue
            dated = audit if i[1] == "day" or (i[1] == "late" and i[2] == 2) else []
            yield i, c, full, seen, q, r, d, audit, dated, [
                truth,
                before,
                before,
                truth if dated else before,
            ]


def experiment(c, full, seen, q, r, d, audit, dated, lang):
    args, opts, kw = fixture(c, full, seen, q, r, d, lang)
    if audit:
        ticket = bind(args[0], opts["replacement"][0], kw["retry"][0], args[3])
        doc = dict(
            role="availability-audit-v1",
            binding=ticket,
            decisions=[["availability", digest(x), digest(y)] for x, y in audit],
        )
        kw["auditor"] = lambda scope: doc if scope == digest(c) else None
    if dated:
        approval = dict(
            role="independent-event-day-v1",
            binding=digest(["event-day-v1", ticket, doc]),
            decisions=[["correct_event_day", digest(x), digest(y)] for x, y in dated],
        )
        kw["dates"] = lambda scope: approval if scope == digest(c) else None
    return read(args, opts, **kw)


def run(stream, out):
    totals = defaultdict(Counter)
    groups = defaultdict(Counter)
    names = ("prior", "isolated", "dated")
    for i, c, full, seen, q, r, d, audit, dated, labels in stream:
        truth = labels[0]
        assert evaluate(c, full) == truth, i
        a = experiment(c, full, seen, q, r, d, audit, dated, "en")
        assert a == experiment(c, full, seen, q, r, d, audit, dated, "ko"), i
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
                    source=digest([c, full, seen, q, r, d, audit, dated]),
                    truth=sorted(truth),
                    prior=a[0]["paths"],
                    isolated=a[1]["paths"],
                    dated=a[2]["paths"],
                    flag=a[0]["flagged"],
                    receipts=[z.get("timing_receipt") for z in a[1:]],
                    holds=[z["excluded"] for z in a],
                ),
                sort_keys=True,
                separators=(",", ":"),
            ),
            file=out,
        )
    return dict(arms=totals, families=groups, language_differences=0)
