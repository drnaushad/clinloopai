"""Reproducible, offline shared-omission and selective restoration analysis."""

import json, sys
from pathlib import Path
from collections import defaultdict, Counter
from publication.origin.cases import cases as old_cases
from publication.origin.run import packet, proofs
from publication.origin.policy import capture, digest
from publication.origin.continuity import guarded_read
from publication.origin.notices import render
from publication.transfer.experiment import score, evaluate
from .policy import register, confirm
from .cases import cases


def setup(c, source, seen):
    p = packet(c, seen)
    log, current = capture(c, source, 3)
    prior = capture(c, source[:-1], 2)[1]

    def custody(scope):
        if digest(c) == scope:
            return dict(
                provenance="independent_pre_export", prior=prior, current=current
            )

    return p, log, custody


def provider(c, rows):
    ref = register(c, rows, 3)
    return lambda scope: ref if digest(c) == scope else None


def audit():
    out = []
    for identity, c, full, seen, labels, _ in old_cases():
        truth, visible, _ = labels
        if not visible - truth:
            continue
        p, log, custody = setup(c, seen, seen)
        notes = [render(r, "en") for r in seen]
        baseline = guarded_read(p, notes, "en", log, custody=custody)
        old = proofs(baseline)
        clean = evaluate(c, seen)
        if not old == clean == visible or len(old - truth) != 1:
            raise ValueError(identity)
        records = {}
        for name, reg in (
            ("absent", None),
            ("independent", provider(c, full)),
            ("shared", provider(c, seen)),
        ):
            ans = confirm(p, notes, "en", log, custody=custody, registry=reg)
            new = proofs(ans)
            if (
                new
                != {"absent": set(), "independent": old & truth, "shared": old}[name]
            ):
                raise ValueError(identity)
            records[name] = dict(score=score(truth, new), state=ans["state"])
        out.append(
            dict(
                id=identity,
                visible_hash=digest([p, log, custody(digest(c)), register(c, seen, 3)]),
                clean_twin_paths=sorted(clean),
                invalid=sorted(old - truth),
                same_target=bool(score(truth, old)["hidden_error"]),
                conditions=records,
            )
        )
    if len(out) != 768:
        raise ValueError("denominator")
    return out


def run(out):
    tallies = defaultdict(Counter)
    groups = defaultdict(Counter)
    for identity, c, full, seen, labels, affected in cases():
        truth, visible, kept, repaired = labels
        if evaluate(c, full) != truth or evaluate(c, seen) != visible:
            raise ValueError(("reference", identity))
        p, log, custody = setup(c, full, seen)
        _, shared, common = setup(c, seen, seen)
        archive = {digest(r): r for r in full}
        separate = provider(c, full)
        same = provider(c, seen)
        texts = {}
        for lang in ("en", "ko"):
            notes = [render(r, lang) for r in seen]
            texts[lang] = notes

            def checked(entries, provider, registry=None, fetch=None):
                return confirm(
                    p,
                    notes,
                    lang,
                    entries,
                    custody=provider,
                    registry=registry,
                    fetch=fetch,
                )

            outputs = dict(
                before=guarded_read(p, notes, lang, shared, custody=common),
                absent=checked(shared, common),
                independent=checked(shared, common, separate),
                shared=checked(shared, common, same),
                intact=guarded_read(p, notes, lang, log, custody=custody),
                backfill=checked(log, custody, separate, archive.get),
            )
            if lang == "en":
                first = outputs
            elif outputs != first:
                raise ValueError(("language", identity))
        test = dict(
            before=visible,
            absent=set(),
            independent=kept,
            shared=visible,
            intact=kept,
            backfill=repaired,
        )
        if len(outputs["intact"]["excluded"]) != affected:
            raise ValueError(identity)
        if outputs["absent"]["state"] != "unconfirmed":
            raise ValueError(identity)
        for name, decision in outputs.items():
            got = proofs(decision)
            if (
                got != test[name]
                or decision["clinical_use"]
                or decision["state"] == "hold"
            ):
                raise ValueError((name, identity, got, test[name]))
            if name in ("independent", "backfill"):
                safe = [r for r in seen if r["key"] not in decision["excluded"]]
                if evaluate(c, safe) != got:
                    raise ValueError("relational")
            counts = score(truth, got)
            tallies[name].update(
                counts,
                cases=1,
                reference_paths=len(truth),
                reference_targets=len({t for t, p in truth}),
                flags=int(decision["flagged"]),
                unconfirmed=int(decision["state"] == "unconfirmed"),
                restored_keys=len(decision.get("restored", [])),
            )
        again = dict(p, rows=seen[::-1] + seen[:2])
        if (
            confirm(
                again,
                [render(r, "ko") for r in again["rows"]],
                "ko",
                log,
                custody=custody,
                registry=separate,
                fetch=archive.get,
            )
            != outputs["backfill"]
        ):
            raise ValueError("replay")
        groups[identity[1]].update(
            cases=1,
            spurious=len(visible - truth),
            valid=len(truth),
            withheld_before=len(truth - kept),
            withheld_after=len(truth - repaired),
        )
        print(
            json.dumps(
                dict(
                    id=identity,
                    input_hash=digest([c, full, seen]),
                    notes_hash=digest(texts),
                    truth=sorted(truth),
                    outcomes=outputs,
                ),
                sort_keys=True,
                separators=(",", ":"),
            ),
            file=out,
        )
    if (
        tallies["before"]["cases"] != 3840
        or tallies["backfill"]["withheld"] >= tallies["intact"]["withheld"]
        or tallies["independent"]["spurious_paths"]
        or tallies["backfill"]["spurious_paths"]
    ):
        raise ValueError("acceptance")
    return dict(
        totals=tallies, families=groups, paired_disagreements=0, clinical_use=False
    )


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir()
    with (folder / "audit.jsonl").open("x") as f:
        for item in audit():
            print(json.dumps(item, sort_keys=True), file=f)
    with (folder / "decisions.jsonl").open("x") as f:
        results = run(f)
    (folder / "summary.json").write_text(
        json.dumps(results, sort_keys=True, indent=1) + "\n"
    )
