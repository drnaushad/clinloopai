"""Frozen synthetic paired evaluation with distinct information arms."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from publication.lineage.cases import cases as previous
from publication.revision.run import fixture, proofs, score, digest, evaluate, bind
from .cases import cases
from .policy import compare


def history():
    with (Path(__file__).parents[1] / "lineage/evidence/fresh.jsonl").open() as f:
        for line, (i, c, full, seen, q, r, d, audit, dates, labels) in zip(
            f, previous(), strict=True
        ):
            rec = json.loads(line)
            assert rec["id"] == i and rec["source"] == digest(
                [c, full, seen, q, r, d, audit, dates]
            )
            before = proofs({"paths": rec["dated"]})
            assert before == labels[-1]
            truth = labels[0]
            if truth == before:
                continue
            joint = dates if i[1] == "mixed_both" else []
            yield i, c, full, seen, q, r, d, audit, dates, joint, [
                truth,
                before,
                before,
                truth if joint or i[1] in ("pending", "mixed_pending") else before,
            ]


def experiment(c, full, seen, q, r, d, audit, dated, joint, lang):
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
    if joint:
        decision = dict(
            role="independent-joint-time-v1",
            binding=digest(["joint-time-v1", ticket, doc, approval]),
            decisions=[["correct_both_times", digest(x), digest(y)] for x, y in joint],
        )
        kw["joint"] = lambda scope: decision if scope == digest(c) else None
    return compare(args, opts, **kw)


def paired(i, c, full, seen, q, r, d, audit, dated, joint, lang):
    answers = experiment(c, full, seen, q, r, d, audit, dated, joint, lang)
    if i[1] not in ("pending", "mixed_pending"):
        return answers
    supplied = [(x, y) for x, y in audit if x["day"] != y["day"]]
    return (
        *answers[:2],
        experiment(c, full, seen, q, r, d, audit, supplied, [], lang)[2],
    )


def run(stream, out):
    totals = defaultdict(Counter)
    groups = defaultdict(Counter)
    names = ("old", "split", "extra")
    for i, c, full, seen, q, r, d, audit, dated, joint, labels in stream:
        truth = labels[0]
        assert evaluate(c, full) == truth, i
        a = paired(i, c, full, seen, q, r, d, audit, dated, joint, "en")
        assert a == paired(i, c, full, seen, q, r, d, audit, dated, joint, "ko"), i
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
                    source=digest([c, full, seen, q, r, d, audit, dated, joint]),
                    truth=sorted(truth),
                    old=a[0]["paths"],
                    split=a[1]["paths"],
                    extra=a[2]["paths"],
                    flag=a[0]["flagged"],
                    receipts=[
                        z.get("component_review") or z.get("timing_receipt")
                        for z in a[1:]
                    ],
                    holds=[z["excluded"] for z in a],
                ),
                sort_keys=True,
                separators=(",", ":"),
            ),
            file=out,
        )
    return dict(arms=totals, families=groups, language_differences=0)
