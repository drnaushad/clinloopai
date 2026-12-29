from collections import Counter, defaultdict
import json
from publication.branches.run import packet, score, proofs, digest, evaluate
from publication.fragments.run import prepare
from .cases import cases, available
from .policy import compare


def experiment(data, lang):
    args, opts, kw, roots = packet(data, lang)
    *main, audit, dates, joint = data

    def respond(scope, h, t):
        if not available(data[0]["patient"]):
            return None
        for pair in audit:
            if pair not in joint and tuple(map(digest, pair)) == (h, t):
                return prepare(*main, [pair], [pair], [pair], lang)[2]["joint"](scope)
        return None

    return compare(args, opts, kw, roots, respond)


def run(stream, out):
    totals = defaultdict(Counter)
    groups = defaultdict(Counter)
    for i, *data, truth, cap, stress in stream:
        assert evaluate(*data[:2]) == truth
        ans = experiment(data, "en")
        assert ans == experiment(data, "ko")
        base, fifo, plan = ans
        assert proofs(base) <= cap <= stress <= truth
        results = {}
        for name, (decision, request) in zip(
            ("first", "prior", "candidate"), ((base, None), fifo, plan)
        ):
            got = proofs(decision)
            assert (
                proofs(base) <= got <= stress
                and not decision["clinical_use"]
                and decision["flagged"] == base["flagged"]
            )
            if not request or not request["response"]:
                assert got == proofs(base)
            m = score(truth, got)
            totals[name].update(
                m,
                cases=1,
                paths=len(truth),
                targets=len({t for t, p in truth}),
                flags=int(decision["flagged"]),
                requests=int(bool(request)),
                responses=int(bool(request and request["response"])),
                improved=int(got != proofs(base)),
            )
            groups[i[2]].update(
                {
                    name + "_withheld": m["withheld"],
                    name + "_missed": m["missed_targets"],
                }
            )
            results[name] = dict(paths=decision["paths"], request=request)
        print(
            json.dumps(
                dict(id=i, source=digest(data), flag=base["flagged"], results=results),
                sort_keys=True,
                separators=(",", ":"),
            ),
            file=out,
        )
    return dict(arms=totals, families=groups, language_differences=0)
