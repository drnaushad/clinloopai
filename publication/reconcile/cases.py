"""Synthetic source observations and predeclared reference path labels."""

import csv, itertools, random
from pathlib import Path


def cases():
    rng = random.Random(830271)
    with Path(__file__).with_name("design.csv").open() as f:
        specs = list(csv.DictReader(f))
    for i, (s, j, distinct, h) in enumerate(
        itertools.product(specs, range(3), range(2), range(144))
    ):
        f = s["family"]
        scope = dict(
            site=500 + h % 11,
            patient=f"가상-Rev-{i}",
            episode=f"Visit-{h}",
            action=("scope", "echo", "ct", "sample")[h % 4],
        )
        c = dict(
            scope,
            targets=["left", "right"] if distinct else ["left"],
            start=1,
            cutoff=900,
        )

        def chain(name, target):
            rows = []
            day = rng.randrange(5, 300)
            for k, kind in enumerate(("performed", "reported", "reviewed")):
                day += rng.randrange(25, 90)
                rows.append(
                    dict(
                        scope,
                        chain=name,
                        target=target,
                        key=f"{name}-{k}-{h}",
                        v=rng.randrange(20, 250),
                        valid=True,
                        kind=kind,
                        day=day,
                        known=day + rng.randrange(9),
                        parent=[rows[-1]["key"], rows[-1]["v"]] if k else None,
                    )
                )
            return rows

        a = chain("검사", "left")
        b = chain("confirm", c["targets"][-1])
        full = a + b
        seen = full.copy()
        x = a[j]
        y = b[(j + h) % 3]
        signed = []
        audit = []

        def archive(row, mode):
            seen.remove(row)
            old = dict(row, v=rng.randrange(1, 16))
            if mode == "day":
                old["day"] -= 1
            if mode == "clock":
                old["known"] += rng.randrange(1, 10)
            if mode == "late":
                old["known"] = a[j + 1]["day"] + 1
            seen.append(old)
            if mode == "signed":
                signed.append(("superseded", old, row))
            else:
                audit.append((old, row))

        if f in ("clock", "gap_clock", "dual_clock", "day", "late"):
            archive(
                x,
                (
                    "late"
                    if f == "late" and j < 2
                    else "day" if f in ("day", "late") else "clock"
                ),
            )
        if f == "gap_clock":
            seen.remove(y)
        if f == "signed":
            archive(x, "signed")
        if f.startswith("dual") and f != "dual_clock" or f == "withdrawal":
            extra = dict(x, v=x["v"] + 1, valid=False, known=800)
            if f == "dual_parent":
                extra["parent"] = [y["key"], y["v"]]
            if f == "dual_retarget":
                extra["target"] = y["target"]
            seen.append(extra)
        if f == "dual_artifact":
            copy = dict(y, valid=False)
            seen.append(copy)
            signed.append(("artifact", copy, y))
        elif f.startswith("dual"):
            archive(y, "clock" if f == "dual_pending" else "signed")
        if f == "void":
            full.append(dict(x, valid=False, v=x["v"] + 1))
        if f == "fork":
            full.append(dict(x, valid=False))
        if f == "unknown":
            full.append(dict(x, v=None))
        q = full.copy()
        r = full.copy()
        for rows in seen, q, r:
            rng.shuffle(rows)
            if h % 7 == 0:
                rows.append(rows[0])

        def gold(k):
            label = s[k]
            if label == "*":
                label = "B" if distinct else "-"
            return {
                (g[0]["target"], tuple((z["key"], z["v"]) for z in g))
                for name, g in zip("AB", (a, b))
                if name in label
            }

        yield [i, f, j, distinct, h], c, full, seen, q, r, signed, audit, [
            gold(k) for k in ("truth", "prior", "component", "audit")
        ]
