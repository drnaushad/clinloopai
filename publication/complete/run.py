from collections import Counter, defaultdict
import json
from publication.branches.run import packet, score, proofs, digest, evaluate
from publication.fragments.run import prepare
from .cases import cases, available
from .policy import experiment


def arms(data, lang):
    args, opts, kw, roots = packet(data, lang)
    *main, audit, dates, joint = data

    def respond(scope, h, t):
        if not available(data[0]["patient"], h):
            return None
        for pair in audit:
            if pair not in joint and tuple(map(digest, pair)) == (h, t):
                return prepare(*main, [pair], [pair], [pair], lang)[2]["joint"](scope)
        return None

    return experiment(args, opts, kw, roots, respond)


def run(stream, out):
    totals = defaultdict(Counter)
    groups = defaultdict(Counter)
    for i, *data, truth, cap, stress in stream:
        assert evaluate(*data[:2]) == truth
        ans = arms(data, "en")
        assert ans == arms(data, "ko"), i
        base = proofs(ans["base"][0])
        assert base <= cap <= stress <= truth
        assert proofs(ans["graph1"][0]) | proofs(ans["fifo1"][0]) <= proofs(
            ans["graph2"][0]
        ), i
        assert not ans["graph3"][0]["budget_conflict"]
        results = {}
        flag = ans["base"][0]["flagged"]
        for name, (decision, requests) in ans.items():
            got = proofs(decision)
            assert (
                base <= got <= stress
                and not decision["clinical_use"]
                and decision["flagged"] == flag
            )
            responses = sum(bool(r["response"]) for r in requests)
            if not responses:
                assert got == base
            m = score(truth, got)
            totals[name].update(
                m,
                cases=1,
                paths=len(truth),
                targets=len({t for t, p in truth}),
                flags=int(flag),
                requests=len(requests),
                responses=responses,
                improved=int(got != base),
            )
            groups[i[2]].update(
                {
                    name + "_withheld": m["withheld"],
                    name + "_missed": m["missed_targets"],
                }
            )
            results[name] = dict(paths=decision["paths"], requests=requests)
        print(
            json.dumps(
                dict(id=i, source=digest(data), flag=flag, results=results),
                sort_keys=True,
                separators=(",", ":"),
            ),
            file=out,
        )
    return dict(arms=totals, families=groups, language_differences=0)
