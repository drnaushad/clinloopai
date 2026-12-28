"""Audit the old cells and retain every fresh paired decision."""

from collections import Counter, defaultdict
from pathlib import Path
import json, sys
from publication.transfer.experiment import evaluate, score
from publication.upstream.run import cases as historical
from publication.upstream.policy import seal, digest, review
from .cases import cases
from .policy import assess, capture
from .notices import read, render, parse


def proofs(out):
    return {(t, tuple(map(tuple, p))) for t, p in out["paths"]}


def packet(c, seen):
    a, b = [seal(c, seen, source, 3) for source in ("export", "journal")]
    return dict(
        c=c,
        rows=seen,
        primary=a,
        ledger=b,
        epoch=3,
        pins=dict(export=digest(a), journal=digest(b)),
    )


def audit():
    counts = defaultdict(Counter)
    errors = []
    for spec, i, a, b, mode, full, inputs in historical():
        if mode != "common_cause":
            continue
        truth = evaluate(inputs["c"], full)
        log, pin = capture(inputs["c"], full, inputs["epoch"])
        before = review(**inputs)
        after = assess(inputs, log, trusted_checkpoint=pin)
        for key, state in (("before", before), ("after", after)):
            counts[key].update(
                score(truth, proofs(state)),
                cases=1,
                reference_paths=len(truth),
                flags=int(state["flagged"]),
            )
        if proofs(before) - truth:
            errors.append(
                dict(
                    family=spec["family"],
                    stage=i,
                    alternative=a,
                    other=b,
                    observed=digest(inputs),
                    spurious=sorted(proofs(before) - truth),
                    blocked=after["excluded"],
                    remaining=sorted(proofs(after) - truth),
                )
            )
    if len(errors) != 72 or counts["after"]["spurious_paths"]:
        raise ValueError("historical")
    return dict(
        counts=counts,
        errors=errors,
        unique_visible=len({e["observed"] for e in errors}),
    )


def run():
    totals = defaultdict(Counter)
    results = []
    for identity, c, full, seen, expected, n in cases():
        truth, visible, kept = expected
        inputs = packet(c, seen)
        old = review(**inputs)
        if evaluate(c, full) != truth or proofs(old) != visible:
            raise ValueError(("gold", identity))
        log, pin = capture(c, full, 3)
        shared, shared_pin = capture(c, seen, 3)
        same = assess(inputs, shared, trusted_checkpoint=shared_pin)
        if proofs(same) != visible:
            raise ValueError("shared blind spot")
        for broken, checkpoint in [(None, None), (log[:-1], pin)]:
            if assess(inputs, broken, trusted_checkpoint=checkpoint)["state"] != "hold":
                raise ValueError("incomplete")
        notes = {}
        decisions = []
        for lang in ("en", "ko"):
            raw = [render(r, lang) for r in seen]
            if [parse(c, x, lang) for x in raw] != seen:
                raise ValueError("notice")
            notes[lang] = raw
            decision = read(inputs, raw, lang, log, pin)
            if (
                proofs(decision) != kept
                or len(decision["excluded"]) != n
                or decision["flagged"] != bool(n)
                or decision["state"] == "hold"
            ):
                raise ValueError(identity)
            decisions.append(decision)
            totals[lang].update(
                score(truth, proofs(decision)),
                cases=1,
                notices=len(raw),
                flags=int(decision["flagged"]),
                reference_paths=len(truth),
                reference_targets=len({t for t, p in truth}),
            )
        if decisions[0] != decisions[1]:
            raise ValueError("language")
        decision = decisions[0]
        retained = [x for x in seen if x["key"] not in decision["excluded"]]
        if evaluate(c, retained) != kept:
            raise ValueError("join")
        if (
            assess(dict(inputs, rows=seen[::-1] + seen), log, trusted_checkpoint=pin)
            != decision
        ):
            raise ValueError("replay")
        for arm, pred in (("prior", old), ("shared", same), ("origin", decision)):
            totals[arm].update(
                score(truth, proofs(pred)),
                cases=1,
                flags=int(pred["flagged"]),
                reference_paths=len(truth),
                reference_targets=len({t for t, p in truth}),
            )
        results.append(
            dict(
                id=identity,
                inputs_hash=digest([c, full, seen]),
                text_hash=digest(notes),
                truth=sorted(truth),
                before=old,
                origin=decision,
                shared=same,
            )
        )
    if len(results) != 1536 or totals["origin"]["spurious_paths"]:
        raise ValueError("acceptance")
    return (
        dict(
            totals=totals,
            clinical_use=False,
            language_disagreements=0,
            unavailable_or_truncated_holds=2 * len(results),
        ),
        results,
    )


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    directory.mkdir()
    for name, data in [("audit", audit()), ("summary", None)]:
        if data is None:
            data, rows = run()
        (directory / (name + ".json")).write_text(
            json.dumps(data, sort_keys=True, indent=1) + "\n"
        )
    with (directory / "decisions.jsonl").open("x") as f:
        for row in rows:
            print(json.dumps(row, sort_keys=True, separators=(",", ":")), file=f)
