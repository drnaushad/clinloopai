"""Finite conformance study. Run using python -B -m publication.transfer.experiment."""

from collections import Counter
import csv, json, itertools
from pathlib import Path
from publication.nature.reference import build
from publication.edges.engine import DirectGraph, DirectTables
from publication.validation.compare import sql
from .guard import digest, inventory, reconcile

root = Path(__file__).parent


def case(family, stage, alt, b):
    c = build(0, "intact", 0)["context"]
    c["targets"] = ["A", "B"] if b else ["A"]

    def chain(label, target):
        out = []
        for j, kind in enumerate(["performed", "reported", "reviewed"]):
            out.append(
                dict(
                    site=c["site"],
                    patient=c["patient"],
                    episode=c["episode"],
                    action=c["action"],
                    target=target,
                    chain=label,
                    kind=kind,
                    key=label + str(j),
                    v=1,
                    valid=True,
                    day=81 + 2 * j,
                    known=81 + 2 * j,
                    parent=[label + str(j - 1), 1] if j else None,
                )
            )
        return out

    rows = (
        chain("A", "A")
        + (chain("C", "A") if alt else [])
        + (chain("B", "B") if b else [])
    )
    x = rows[stage]
    void = dict(x, v=2, valid=False)
    conflict = dict(x, valid=False)
    if family == "intact":
        return c, rows, rows
    if family == "duplicate":
        return c, rows, rows + [x]
    if family == "lost_fact":
        return c, rows, rows[:stage] + rows[stage + 1 :]
    if family == "added_conflict":
        return c, rows, rows + [conflict]
    if family == "same_count_substitution":
        return c, rows[:stage] + [conflict] + rows[stage + 1 :], rows
    if family == "retained_void":
        return c, rows + [void], rows + [void]
    if family == "lost_stale":
        current = rows.copy()
        current[stage] = dict(x, v=2)
        if stage < 2:
            current[stage + 1] = dict(rows[stage + 1], parent=[x["key"], 2])
        return c, current + [x], current
    extra = {
        "lost_void": void,
        "lost_conflict": conflict,
        "lost_unknown": dict(x, v=None),
        "lost_reassignment": dict(x, v=2, target="B"),
        "lost_late_correction": dict(x, v=2, known=109, chain="corrected"),
    }[family]
    return c, rows + [extra], rows


def paths(d):
    return {(t, p) for t, v in d.items() for p in v}


def evaluate(c, rows):
    g = DirectGraph(c)
    t = DirectTables(c)
    for x in rows:
        g.add(x)
        t.add(x)
    if g.result() != t.result() or g.result() != sql(c, rows):
        raise ValueError("join disagreement")
    return paths(g.paths)


def gold(label, stage, alt, b, include):
    labels = (["A"] if include else []) + (["C"] if alt else []) + (["B"] if b else [])
    return {
        (
            "B" if k == "B" else "A",
            tuple(
                (
                    k + str(i),
                    2 if label == "lost_stale" and k == "A" and stage == i else 1,
                )
                for i in range(3)
            ),
        )
        for k in labels
    }


def score(truth, pred):
    a, b = ({t for t, p in v} for v in (truth, pred))
    return dict(
        spurious_paths=len(pred - truth),
        retained=len(pred & truth),
        withheld=len(truth - pred),
        spurious_targets=len(b - a),
        missed_targets=len(a - b),
        hidden_error=int(bool(pred - truth) and not b - a),
    )


def run():
    results = []
    totals = {}
    with (root / "design.csv").open() as f:
        design = list(csv.DictReader(f))
    for spec, i, alt, b in itertools.product(design, range(3), range(2), range(2)):
        name = spec["family"]
        c, full, seen = case(name, i, alt, b)
        expected = inventory(c, full)
        pin = digest(expected)
        obs = inventory(c, seen)
        ref = evaluate(c, full)
        raw = evaluate(c, seen)
        out = reconcile(c, seen, expected, pin)
        scoped = paths(out["paths"])
        clean = [x for x in seen if x["key"] not in out["keys"]]
        if scoped != evaluate(c, clean) or out != reconcile(
            c, seen[::-1] + seen, expected, pin
        ):
            raise ValueError("replay")
        for field, value in [("full", ref), ("received", raw), ("scoped", scoped)]:
            if value != gold(name, i, alt, b, int(spec[field])):
                raise ValueError((name, i, field))
        bad = bool(int(spec["affected"]))
        if (
            out["keys"] != (["A" + str(i)] if bad else [])
            or out["flagged"] != bad
            or out["state"] == "hold"
        ):
            raise ValueError("flag")
        ek, ok = expected["keys"], obs["keys"]
        delta = {
            k for k in ek.keys() | ok.keys() if len(ek.get(k, ())) != len(ok.get(k, ()))
        }
        counted = evaluate(c, [x for x in seen if x["key"] not in delta])
        arms = {
            "received": (raw, False),
            "count": (counted, bool(delta)),
            "blanket": (set() if expected != obs else raw, expected != obs),
            "scoped": (scoped, out["flagged"]),
        }
        row = dict(
            family=name,
            stage=i,
            alternative=alt,
            unrelated=b,
            packet_hash=digest([c, full, seen]),
            source_paths=sorted(ref),
            outcomes={},
        )
        for k, (pred, flag) in arms.items():
            s = score(ref, pred)
            totals.setdefault(k, Counter()).update(
                s,
                packets=1,
                flags=int(flag),
                reference_paths=len(ref),
                reference_targets=len({t for t, p in ref}),
            )
            row["outcomes"][k] = dict(paths=sorted(pred), flag=flag, **s)
        results.append(row)
    c, full, seen = case("lost_void", 1, 0, 0)
    wrong = inventory(c, seen)
    upstream = reconcile(c, seen, wrong, digest(wrong))
    if (
        len(results) != 144
        or totals["scoped"]["spurious_paths"]
        or upstream["supported"] != ["A"]
    ):
        raise ValueError("acceptance")
    return dict(
        totals=totals, upstream_failure=upstream, clinical_use=False, results=results
    )


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
