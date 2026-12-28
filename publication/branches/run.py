import json
from collections import Counter, defaultdict
from publication.fragments.run import prepare, proofs, score, digest, evaluate
from publication.fragments.policy import reconcile
from .policy import review
from .cases import cases


def packet(data, lang):
    *main, audit, dates, joint = data
    args, opts, kw = prepare(*main, [], [], [], lang)
    assert kw.pop("resolver") is None
    roots = []
    for pair in audit:
        doc = prepare(
            *main,
            [pair],
            [pair] if pair in dates else [],
            [pair] if pair in joint else [],
            lang
        )[2]
        roots.append(tuple(doc.get(k) for k in ("auditor", "dates", "joint")))
    return args, opts, kw, roots


def arms(data, lang):
    args, opts, kw, roots = packet(data, lang)
    if not roots:
        b = reconcile(args, opts, [], **kw)[1]
        return [b["paths"]], b
    first, b = review(args, opts, roots=roots, **kw)
    singles = [first] + [
        reconcile(args, opts, [], **kw, auditor=a, dates=d, joint=j)[1]
        for a, d, j in roots[1:]
    ]
    assert all(x["flagged"] == b["flagged"] and not x["clinical_use"] for x in singles)
    return [x["paths"] for x in singles], b


def run(stream, out):
    totals = defaultdict(Counter)
    groups = defaultdict(Counter)
    for i, *data, truth, cap, stress in stream:
        assert evaluate(*data[:2]) == truth
        singles, b = arms(data, "en")
        assert (singles, b) == arms(data, "ko")
        sets = [proofs(dict(paths=x)) for x in singles]
        prior = set.union(*sets)
        assert not b["clinical_use"]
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
                    receipt=b.get("branches"),
                    flag=b["flagged"],
                ),
                sort_keys=True,
                separators=(",", ":"),
            ),
            file=out,
        )
    return dict(arms=totals, families=groups, language_differences=0)
