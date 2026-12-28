"""Predeclared independent path labels. No graph or policy imports."""

import csv, itertools, random
from pathlib import Path


def cases():
    rng = random.Random(671031)
    with Path(__file__).with_name("design.csv").open() as f:
        specs = list(csv.DictReader(f))
    for i, (s, j, distinct, h) in enumerate(
        itertools.product(specs, range(3), range(2), range(192))
    ):
        f = s["family"]
        scope = dict(
            patient=f"시점-J-{i}",
            site=820 + h % 15,
            episode=f"Loop-{h}",
            action=("ct", "scope", "sample", "echo")[h % 4],
        )
        c = dict(
            scope, start=15, cutoff=1200, targets=["M", "N"] if distinct else ["M"]
        )

        def group(chain, target):
            g = []
            day = rng.randrange(35, 400)
            for k, kind in enumerate(("performed", "reported", "reviewed")):
                day += rng.randrange(32, 150)
                g.append(
                    dict(
                        scope,
                        chain=chain,
                        target=target,
                        key=f"{chain}-{k}-{h}",
                        v=rng.randrange(30, 600),
                        day=day,
                        known=day + rng.randrange(4, 15),
                        kind=kind,
                        parent=[g[-1]["key"], g[-1]["v"]] if k else None,
                        valid=True,
                    )
                )
            return g

        a = group("진료", "M")
        b = group("Support", c["targets"][-1])
        full = a + b
        seen = full.copy()
        x = a[j]
        y = b[(j + h) % 3]
        audit = []
        dates = []
        joint = []

        def replace(row, **fields):
            z = dict(row, v=rng.randrange(1, 25), **fields)
            seen.remove(row)
            seen.append(z)
            audit.append((z, row))
            if f != "pending":
                dates.append((z, row))
            return z

        if f in ("date", "pending"):
            replace(x, day=x["day"] - 3)
        if f in ("joint", "joint_unsigned", "split_joint", "split_both"):
            z = replace(
                x,
                day=x["day"] - rng.randrange(1, 8),
                known=x["known"] + rng.randrange(1, 8),
            )
            if f in ("joint", "split_joint"):
                joint.append((z, x))
        if f in ("joint_early", "split_early"):
            k = max(1, j)
            z = replace(
                a[k],
                day=a[k - 1]["known"] - 1,
                known=a[k]["known"] + int(f == "joint_early"),
            )
            if f == "joint_early":
                joint.append((z, a[k]))
        if f in ("joint_late", "split_late"):
            k = min(j, 1)
            z = replace(a[k], day=a[k]["day"] - 1, known=a[k + 1]["day"] + 1)
            joint.append((z, a[k]))
        if f == "bridge":
            replace(x, day=x["day"] - 1, parent=[y["key"], y["v"]])
        if f == "redirect":
            replace(
                x, day=x["day"] - 1, target=c["targets"][-1] if distinct else "outside"
            )
        if f.startswith("split") or f in ("bridge", "redirect"):
            replace(y, day=y["day"] - 2)
        if f == "withdrawal":
            seen.append(dict(x, v=x["v"] + 1, known=1010, valid=False))
        if f == "source_void":
            full.append(dict(x, v=x["v"] + 1, valid=False))
        if f == "source_fork":
            full.append(dict(x, valid=False))
        q = full.copy()
        r = full.copy()
        for seq in seen, q, r, audit, dates:
            rng.shuffle(seq)
        if h % 5 == 0:
            seen.append(seen[0])

        def gold(col):
            code = s[col]
            if code == "*":
                code = "B" if distinct else "-"
            return {
                (g[0]["target"], tuple((z["key"], z["v"]) for z in g))
                for name, g in zip("AB", (a, b))
                if name in code
            }

        yield [i, f, j, distinct, h], c, full, seen, q, r, [], audit, dates, joint, [
            gold(k) for k in ("truth", "old", "split", "extra")
        ]
