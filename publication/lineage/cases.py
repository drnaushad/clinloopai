"""Fictional packet generator independent of the verifier."""

from pathlib import Path
import csv, itertools, random


def cases():
    rng = random.Random(517253)
    with Path(__file__).with_name("design.csv").open() as fp:
        specs = list(csv.DictReader(fp))
    for i, (s, j, distinct, h) in enumerate(
        itertools.product(specs, range(3), range(2), range(168))
    ):
        f = s["family"]
        scope = dict(
            patient=f"F-시간-{i}",
            site=702 + h % 12,
            episode=f"회차-{h}",
            action=("echo", "sample", "ct", "scope")[h % 4],
        )
        c = dict(
            scope, targets=["X", "Y"] if distinct else ["X"], start=10, cutoff=1000
        )

        def group(chain, target):
            g = []
            day = rng.randrange(30, 300)
            for k, kind in enumerate(("performed", "reported", "reviewed")):
                day += rng.randrange(30, 110)
                g.append(
                    dict(
                        scope,
                        key=f"{chain}-{h}-{k}",
                        kind=kind,
                        chain=chain,
                        target=target,
                        day=day,
                        known=day + rng.randrange(4, 11),
                        v=rng.randrange(20, 300),
                        valid=True,
                        parent=[g[-1]["key"], g[-1]["v"]] if g else None,
                    )
                )
            return g

        a = group("시간", "X")
        b = group("Other", c["targets"][-1])
        full = a + b
        seen = full.copy()
        x = a[j]
        y = b[(h + j) % 3]
        audit = []
        dated = []

        def prior(row, **fields):
            z = dict(row, v=rng.randrange(1, 19), **fields)
            seen.remove(row)
            seen.append(z)
            audit.append((z, row))
            return z

        if f in ("day", "pending", "mixed_day", "mixed_pending"):
            z = prior(x, day=x["day"] - rng.randrange(1, 9))
            if f in ("day", "mixed_day"):
                dated.append((z, x))
        if f in ("late", "mixed_late"):
            idx = min(j, 1)
            prior(a[idx], known=a[idx + 1]["day"] + 1)
        if f == "clock":
            prior(x, known=x["known"] + 2)
        if f == "shared_chain":
            prior(x, known=x["known"] + 2, chain=y["chain"])
        if f == "changed_target":
            prior(x, known=x["known"] + 2, target="Y" if distinct else "outside")
        if f == "premature_day":
            k = max(j, 1)
            z = prior(a[k], day=a[k - 1]["known"] - 1)
            dated.append((z, a[k]))
        if f == "mixed_both":
            z = prior(x, day=x["day"] - 2, known=x["known"] + 1)
            dated.append((z, x))
        if f == "withdrawal":
            seen.append(dict(x, v=x["v"] + 1, valid=False, known=900))
        if f.startswith("mixed") or f in (
            "shared_chain",
            "changed_target",
            "premature_day",
            "withdrawal",
        ):
            prior(y, known=y["known"] + 1)
        if f == "source_void":
            full.append(dict(x, v=x["v"] + 1, valid=False))
        if f == "source_fork":
            full.append(dict(x, valid=False))
        if f == "unknown":
            full.append(dict(x, v=None))
        q = full.copy()
        r = full.copy()
        for seq in seen, q, r, audit:
            rng.shuffle(seq)
        if h % 4 == 0:
            seen.append(seen[-1])

        def gold(col):
            label = s[col]
            if label == "*":
                label = "B" if distinct else "-"
            return {
                (g[0]["target"], tuple((z["key"], z["v"]) for z in g))
                for name, g in zip("AB", (a, b))
                if name in label
            }

        yield [i, f, j, distinct, h], c, full, seen, q, r, [], audit, dated, [
            gold(col) for col in ("truth", "prior", "isolated", "dated")
        ]
