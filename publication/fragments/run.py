"""Frozen synthetic paired evaluation with distinct information arms."""

import json
from collections import Counter, defaultdict
from pathlib import Path
from publication.revision.run import fixture, proofs, score, digest, evaluate, bind
from .cases import cases
from publication.mixed.policy import evaluate_packet
from .policy import reconcile


def prepare(c, full, seen, q, r, d, audit, dated, joint, lang):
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
    return args, opts, kw


def arms(data, lang):
    *main, joint = data
    args, opts, kw = prepare(*main, joint[:1], lang)
    docs = [prepare(*main, [pair], lang)[2]["joint"] for pair in joint[1:]]
    first, final = reconcile(args, opts, docs, **kw)
    singles = [first] + [
        evaluate_packet(args, opts, **dict(kw, joint=fn))[1] for fn in docs
    ]
    assert all(
        x["flagged"] == final["flagged"] and not x["clinical_use"] for x in singles
    )
    assert not final["clinical_use"]
    return [x["paths"] for x in singles], final


def run(stream, out):
    totals = defaultdict(Counter)
    groups = defaultdict(Counter)
    for i, *data, truth, cap, stress in stream:
        assert evaluate(*data[:2]) == truth
        singles, b = arms(data, "en")
        assert (singles, b) == arms(data, "ko")
        sets = [proofs(dict(paths=x)) for x in singles]
        prior = set.union(*sets)
        assert prior <= proofs(b) <= cap <= stress <= truth, i
        for arm, got in [
            ("first", sets[0]),
            ("prior", prior),
            ("candidate", proofs(b)),
        ]:
            m = score(truth, got)
            totals[arm].update(
                m,
                cases=1,
                paths=len(truth),
                targets=len({t for t, p in truth}),
                eligible_held=len(cap - got),
                flags=int(b["flagged"]),
            )
            groups[i[2]].update(
                {arm + "_withheld": m["withheld"], arm + "_missed": m["missed_targets"]}
            )
        print(
            json.dumps(
                dict(
                    id=i,
                    source=digest(data),
                    truth=sorted(truth),
                    stress=sorted(stress),
                    ceiling=sorted(cap),
                    singles=singles,
                    prior=sorted(prior),
                    candidate=b["paths"],
                    receipt=b.get("fragments"),
                    flag=b["flagged"],
                ),
                sort_keys=True,
                separators=(",", ":"),
            ),
            file=out,
        )
    return dict(arms=totals, families=groups, language_differences=0)
