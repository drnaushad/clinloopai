"""Generate audit inputs, exact decisions and paired totals from frozen cells."""

from collections import Counter, defaultdict
from pathlib import Path
import csv, itertools, json, sys
from publication.transfer.experiment import case, score, paths, gold, evaluate
from publication.transfer.guard import reconcile
from .policy import review, seal, digest

root = Path(__file__).parent
modes = ("full", "missing", "stale", "same_origin", "common_cause", "extra_loss")


def cases():
    with (root.parent / "transfer" / "design.csv").open() as f:
        specs = list(csv.DictReader(f))
    for spec, i, a, b in itertools.product(specs, range(3), range(2), range(2)):
        c, full, seen = case(spec["family"], i, a, b)
        primary = seal(c, seen, "export", 2)
        for mode in modes:
            witness = (
                seen
                if mode == "common_cause"
                else (
                    [r for r in full if r["key"] != "A0"]
                    if mode == "extra_loss"
                    else full
                )
            )
            second = (
                None
                if mode == "missing"
                else seal(
                    c,
                    witness,
                    "export" if mode == "same_origin" else "journal",
                    1 if mode == "stale" else 2,
                )
            )
            yield spec, i, a, b, mode, full, dict(
                c=c,
                rows=seen,
                primary=primary,
                ledger=second,
                epoch=2,
                pins=dict(export=digest(primary), journal=digest(second)),
            )


def run():
    totals = defaultdict(Counter)
    records = []
    for spec, i, a, b, mode, full, inputs in cases():
        c, rows = inputs["c"], inputs["rows"]

        def expected(col):
            return gold(spec["family"], i, a, b, int(spec[col]))

        ref = expected("full")
        primary = inputs["primary"]["manifest"]
        old = paths(reconcile(c, rows, primary, digest(primary))["paths"])
        result = review(**inputs)
        new = {(t, tuple(map(tuple, p))) for t, p in result["paths"]}
        if old != expected("received") or evaluate(c, full) != ref:
            raise ValueError("historical truth")
        if result != review(**dict(inputs, rows=rows[::-1] + rows)):
            raise ValueError("order")
        if mode == "full" and (
            new != expected("scoped")
            or result["excluded"] != (["A" + str(i)] if int(spec["affected"]) else [])
            or result["flagged"] != bool(int(spec["affected"]))
        ):
            raise ValueError("scoped")
        if mode in ("missing", "stale", "same_origin") and (
            new or result["state"] != "hold"
        ):
            raise ValueError("invalid trust")
        if mode == "common_cause" and (new != old or result["flagged"]):
            raise ValueError("common cause")
        safe = (
            []
            if result["state"] == "hold"
            else [r for r in rows if r["key"] not in result["excluded"]]
        )
        if evaluate(c, safe) != new:
            raise ValueError("relational comparison")
        metrics = {}
        for arm, pred, flag in (
            ("primary", old, False),
            ("blanket", set() if result["flagged"] else new, result["flagged"]),
            ("scoped", new, result["flagged"]),
        ):
            metrics[arm] = score(ref, pred)
            totals[mode + "/" + arm].update(
                metrics[arm],
                packets=1,
                reference_paths=len(ref),
                reference_targets=len({t for t, p in ref}),
                flags=int(flag),
            )
        records.append(
            dict(
                id=[spec["family"], i, a, b, mode],
                inputs=inputs,
                decision=result,
                metrics=metrics,
            )
        )
    if len(records) != 864 or not totals["common_cause/scoped"]["spurious_paths"]:
        raise ValueError("design")
    return records, totals


if __name__ == "__main__":
    records, totals = run()
    if len(sys.argv) == 2:
        with open(sys.argv[1], "x") as out:
            for r in records:
                print(json.dumps(r, separators=(",", ":"), sort_keys=True), file=out)
    print(json.dumps(totals, sort_keys=True, indent=2))
