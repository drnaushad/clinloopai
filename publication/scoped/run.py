"""Matched comparison. Extra evidence is a separate hypothetical input."""

import json, sys
from pathlib import Path
from collections import Counter, defaultdict
from publication.revision.run import fixture, proofs, evaluate, digest, score
from publication.revision.cases import cases as previous
from .policy import compare
from .cases import cases


def history():
    with (Path(__file__).parents[1] / "revision/evidence/fresh.jsonl").open() as f:
        for line, (i, c, full, seen, q, r, d, labels) in zip(
            f, previous(), strict=True
        ):
            rec = json.loads(line)
            assert i == rec["id"] and rec["source"] == digest([c, full, seen, q, r, d])
            prior = proofs({"paths": rec["verified"]})
            assert prior == labels[-1]
            truth = labels[0]
            if prior == truth:
                continue
            extra = []
            if i[1] in ("archive_unsigned", "collision_pending"):
                x = next(z for z in seen if z not in full)
                y = next(z for z in full if z["key"] == x["key"])
                extra = [("superseded" if x["valid"] else "artifact", x, y)]
            yield i, c, full, seen, q, r, d, extra, [
                truth,
                prior,
                prior,
                truth if extra or i[1] == "still_incomplete" else prior,
            ]


def run(stream, out):
    totals = defaultdict(Counter)
    groups = defaultdict(Counter)
    for i, c, full, seen, q, r, d, extra, labels in stream:
        truth = labels[0]
        assert evaluate(c, full) == truth, i
        more = i[1] in ("retry_missing", "still_incomplete")
        for lang in ("en", "ko"):

            def check(retry, decisions):
                args, opts, kw = fixture(c, full, seen, q, retry, decisions, lang)
                return compare(args, opts, **kw)

            old, scoped = check(r, d)
            added = (
                check(full if more else r, d + extra)[1] if extra or more else scoped
            )
            outcomes = dict(baseline=old, scoped=scoped, additional=added)
            if lang == "en":
                first = outcomes
            else:
                assert outcomes == first, i
        last = set()
        for name, expected in zip(outcomes, labels[1:], strict=True):
            ans = outcomes[name]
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
                    scoped=scoped["paths"],
                    additional=added["paths"],
                    flag=scoped["flagged"],
                    receipt=scoped["receipt"] if scoped != old else None,
                    blocked=scoped["excluded"],
                    extra_receipt=added["receipt"] if added != scoped else None,
                ),
                sort_keys=True,
                separators=(",", ":"),
            ),
            file=out,
        )
    return dict(arms=totals, families=groups, language_differences=0)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    root = Path(sys.argv[1])
    root.mkdir()
    summary = {}
    for name, stream, n in (("historical", history, 2400), ("fresh", cases, 10752)):
        with (root / (name + ".jsonl")).open("x") as out:
            summary[name] = run(stream(), out)
            a = summary[name]["arms"]
            assert a["baseline"]["cases"] == n
            if name == "fresh":
                for m in ("withheld", "missed_targets"):
                    assert a["scoped"][m] < a["baseline"][m]
    (root / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n"
    )
