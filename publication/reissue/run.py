"""Compare independently scripted worlds using exact evidence paths."""
from copy import deepcopy

import json, sys
from pathlib import Path
from collections import Counter, defaultdict
from publication.confirmation.run import (
    setup,
    provider,
    register,
    proofs,
    render,
    digest,
    capture,
    confirm,
    evaluate,
    score,
)
from publication.confirmation.cases import cases as previous
from publication.upstream.policy import seal
from .cases import cases
from .policy import verify, binding


def inputs(c, full, seen, renewed, disposition, lang):
    p, l, old = setup(c, full, seen)
    q = dict(
        p,
        rows=renewed,
        epoch=4,
        primary=seal(c, renewed, "export", 4),
        ledger=seal(c, renewed, "journal", 4),
    )
    q["pins"] = dict(export=digest(q["primary"]), journal=digest(q["ledger"]))
    ticket = binding(p, q, l)
    custody = dict(
        provenance="independent_pre_export",
        prior=deepcopy(old(digest(c))["current"]),
        current=capture(c, full, 4)[1],
    )
    rec = dict(
        role="independent-reissue-v1",
        binding=ticket,
        custody=custody,
        register=register(c, full, 4),
    )
    proof = dict(
        role="transport-error-v1",
        binding=ticket,
        rejected=sorted(map(digest, disposition)),
    )

    def scoped(v):
        return lambda s: v if s == digest(c) else None

    def texts(rows):
        return [render(r, lang) for r in rows]

    return (p, texts(seen), lang, l), dict(
        custody=old,
        registry=provider(c, full),
        fetch={digest(r): r for r in full}.get,
        replacement=(q, texts(renewed)),
        authority=scoped(rec),
        adjudicator=scoped(proof) if disposition else None,
    )


def history():
    ledger = Path(__file__).parents[1] / "confirmation/evidence/decisions.jsonl"
    with ledger.open() as f:
        for line, (i, c, full, seen, labels, _) in zip(f, previous(), strict=True):
            rec = json.loads(line)
            assert i == rec["id"] and digest([c, full, seen]) == rec["input_hash"]
            before = proofs(rec["outcomes"]["backfill"])
            assert before == labels[-1]
            if labels[0] - before:
                # Historical cases have no actual adjudication. This arm is counterfactual.
                extra = (
                    [dict(full[i[2]], valid=False)] if i[1] == "extra_collision" else []
                )
                yield i, c, full, seen, full, extra, [
                    labels[0],
                    before,
                    before if extra else labels[0],
                    labels[0],
                ]


def run(stream, out):
    totals = defaultdict(Counter)
    groups = defaultdict(Counter)
    for i, c, full, seen, renewed, disp, labels in stream:
        truth = labels[0]
        assert evaluate(c, full) == truth, i
        for lang in ("en", "ko"):
            args, kw = inputs(c, full, seen, renewed, disp, lang)
            baseline = confirm(
                *args, **{k: kw[k] for k in ("custody", "registry", "fetch")}
            )
            no = verify(*args, **dict(kw, adjudicator=None))
            yes = verify(*args, **kw) if disp else no
            outcomes = dict(prior=baseline, reissue=no, adjudicated=yes)
            if lang == "en":
                first = outcomes
            else:
                assert first == outcomes, i
        for (name, ans), expected in zip(outcomes.items(), labels[1:], strict=True):
            got = proofs(ans)
            assert (
                got == expected
                and labels[1] <= got <= truth
                and not ans["clinical_use"]
            ), (i, name, got, expected)
            assert not baseline["flagged"] or ans["flagged"], i
            counts = score(truth, got)
            totals[name].update(
                counts,
                cases=1,
                flags=int(ans["flagged"]),
                targets=len({t for t, p in truth}),
                paths=len(truth),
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
                    source=digest([c, full, seen, renewed, disp]),
                    truth=sorted(truth),
                    prior=baseline["paths"],
                    reissue=no["paths"],
                    final=yes["paths"],
                    receipt=yes["receipt"],
                    excluded=yes["excluded"],
                    flag=yes["flagged"],
                ),
                sort_keys=True,
                separators=(",", ":"),
            ),
            file=out,
        )
    assert totals["prior"]["missed_targets"] > totals["adjudicated"]["missed_targets"]
    return dict(arms=totals, families=groups, language_differences=0)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    folder = Path(sys.argv[1])
    folder.mkdir()
    result = {}
    for name, source, count in [("historical", history, 384), ("fresh", cases, 6144)]:
        with (folder / (name + ".jsonl")).open("x") as out:
            result[name] = run(source(), out)
            assert result[name]["arms"]["prior"]["cases"] == count
    (folder / "summary.json").write_text(
        json.dumps(result, sort_keys=True, indent=2) + "\n"
    )
