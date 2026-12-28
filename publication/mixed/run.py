"""Frozen synthetic paired evaluation with distinct information arms."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from publication.revision.run import fixture, proofs, score, digest, evaluate, bind
from .cases import cases
from .policy import evaluate_packet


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
    return evaluate_packet(args, opts, **kw)


def run(stream, out):
    totals = defaultdict(Counter)
    groups = defaultdict(Counter)
    for (
        i,
        c,
        full,
        seen,
        q,
        r,
        signed,
        audit,
        dates,
        joint,
        truth,
        ceiling,
        stress,
    ) in stream:
        assert evaluate(c, full) == truth, i
        args = (c, full, seen, q, r, signed, audit, dates, joint)
        a, b = experiment(*args, "en")
        assert (a, b) == experiment(*args, "ko"), i
        assert (
            proofs(a) <= proofs(b) <= ceiling <= stress <= truth
            and a["flagged"] == b["flagged"]
            and not a["clinical_use"]
            and not b["clinical_use"]
        ), i

        for arm, ans in (("prior", a), ("candidate", b)):
            got = proofs(ans)
            counts = score(truth, got)
            totals[arm].update(
                counts,
                cases=1,
                paths=len(truth),
                targets=len({t for t, p in truth}),
                retained_under_stress=len(got & stress),
                direct_invalid=len(truth - stress),
                connected_holds=len(stress - ceiling),
                eligible_held=len(ceiling - got),
                flags=int(ans["flagged"]),
            )
            groups[i[1]].update(
                {
                    arm + "_withheld": counts["withheld"],
                    arm + "_missed": counts["missed_targets"],
                }
            )
        print(
            json.dumps(
                dict(
                    id=i,
                    source=digest([*args]),
                    truth=sorted(truth),
                    stress=sorted(stress),
                    ceiling=sorted(ceiling),
                    prior=a["paths"],
                    candidate=b["paths"],
                    receipt=b.get("trace"),
                    holds=b["excluded"],
                    flag=b["flagged"],
                ),
                separators=(",", ":"),
                sort_keys=True,
            ),
            file=out,
        )
    return dict(arms=totals, families=groups, language_differences=0)
