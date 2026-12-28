"""Frozen source events and independent chain-level labels."""

from pathlib import Path
import random, csv, itertools


def cases():
    rng = random.Random(491062)
    with Path(__file__).with_name("design.csv").open() as f:
        specs = list(csv.DictReader(f))
    for i, (s, j, distinct, k) in enumerate(
        itertools.product(specs, range(3), range(2), range(112))
    ):
        family = s["family"]
        subject = dict(
            site=201 + k % 9,
            patient=f"시뮬-SC-{i}",
            episode=f"Round{k}",
            action=("sample", "scope", "ct", "echo")[k % 4],
        )
        c = dict(
            subject, start=1, cutoff=800, targets=["A", "B"] if distinct else ["A"]
        )

        def chain(label, target):
            group = []
            day = rng.randrange(20, 250)
            for h, kind in enumerate(("performed", "reported", "reviewed")):
                day += rng.randrange(18, 96)
                group.append(
                    dict(
                        subject,
                        kind=kind,
                        chain=label,
                        target=target,
                        key=f"{label}-{k}-{h}",
                        v=rng.randrange(15, 490),
                        valid=True,
                        day=day,
                        known=day + rng.randrange(12),
                        parent=[group[-1]["key"], group[-1]["v"]] if h else None,
                    )
                )
            return group

        a = chain("주요", "A")
        b = chain("Parallel", c["targets"][-1])
        x = a[j]
        y = b[(j + k) % 3]
        full = a + b
        seen = full.copy()
        extra = []
        defect = family.removeprefix("mixed_")
        if family.startswith("mixed_"):
            seen.remove(y)
        if defect in ("unsigned", "change", "changed"):
            seen.remove(x)
            older = dict(x, v=rng.randrange(1, 13))
            if defect != "unsigned":
                older["known"] += 1
            else:
                extra = [("superseded", older, x)]
            seen.append(older)
        if defect == "collision":
            artifact = dict(x, valid=False)
            seen.append(artifact)
            extra = [("artifact", artifact, x)]
        if defect in ("later", "retarget"):
            seen.append(
                dict(
                    x,
                    v=x["v"] + 1,
                    known=730,
                    valid=False,
                    target=c["targets"][-1] if defect == "retarget" else "A",
                )
            )
        if family == "true_void":
            full.append(dict(x, v=x["v"] + 1, valid=False))
        if family == "source_conflict":
            full.append(dict(x, valid=False))
        if family == "unknown":
            full.append(dict(x, v=None))
        if family == "bad_link":
            a[1]["parent"][1] += 3
        q = full.copy()
        r = full.copy()
        if family in ("retry_missing", "gap"):
            seen.remove(x)
            q.remove(x)
            if family == "retry_missing":
                r.remove(x)
        for seq in (seen, q, r):
            rng.shuffle(seq)
            if k % 5 == 0:
                seq.append(seq[-1])

        def gold(column):
            code = s[column]
            if code == "*":
                code = "B" if distinct else "-"
            return {
                (g[0]["target"], tuple((z["key"], z["v"]) for z in g))
                for name, g in zip("AB", (a, b))
                if name in code
            }

        yield [i, family, j, distinct, k], c, full, seen, q, r, [], extra, [
            gold(col) for col in ("truth", "baseline", "scoped", "additional")
        ]
