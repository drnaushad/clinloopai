"""Frozen synthetic paired evaluation with distinct information arms."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from publication.joint.cases import cases as previous
from publication.revision.run import fixture, proofs, score, digest, evaluate, bind
from .cases import cases
from .policy import resolve


def history():
    with (Path(__file__).parents[1] / "joint/evidence/fresh.jsonl").open() as f:
        for line, (i, c, full, seen, q, r, d, audit, dates, joint, labels) in zip(
            f, previous(), strict=True
        ):
            rec = json.loads(line)
            assert rec["id"] == i and rec["source"] == digest(
                [c, full, seen, q, r, d, audit, dates, joint]
            )
            before = proofs({"paths": rec["extra"]})
            assert before == labels[-1]
            truth = labels[0]
            if truth == before:
                continue
            assert i[1] != "pending"
            pending = (
                [(x, y) for x, y in dates if x["known"] != y["known"]]
                if i[1] in ("joint_unsigned", "split_both")
                else []
            )
            yield i, c, full, seen, q, r, d, audit, dates, joint, pending, [
                truth,
                before,
                before,
                truth if pending else before,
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
    return resolve(args, opts, **kw)


def paired(i, c, full, seen, q, r, d, audit, dated, joint, pending, lang):
    old, split = experiment(c, full, seen, q, r, d, audit, dated, joint, lang)
    extra = (
        experiment(c, full, seen, q, r, d, audit, dated, joint + pending, lang)[1]
        if pending
        else split
    )
    return old, split, extra


def run(stream, out):
    totals = defaultdict(Counter)
    groups = defaultdict(Counter)
    names = ("old", "split", "extra")
    for i, c, full, seen, q, r, d, audit, dated, joint, pending, labels in stream:
        truth = labels[0]
        assert evaluate(c, full) == truth, i
        a = paired(i, c, full, seen, q, r, d, audit, dated, joint, pending, "en")
        assert a == paired(
            i, c, full, seen, q, r, d, audit, dated, joint, pending, "ko"
        ), i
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
                    source=digest(
                        [c, full, seen, q, r, d, audit, dated, joint, pending]
                    ),
                    truth=sorted(truth),
                    old=a[0]["paths"],
                    split=a[1]["paths"],
                    extra=a[2]["paths"],
                    flag=a[0]["flagged"],
                    receipts=[
                        z.get("joint_review") or z.get("component_review")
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
