"""Independent fictional factorial histories with a per-chain support ceiling."""

from itertools import product
from random import Random

STATES = (
    "clean",
    "split",
    "date",
    "both",
    "early",
    "late",
    "unsigned",
    "withdrawn",
)
INVALID = {"early", "late", "withdrawn"}
HELD = INVALID | {"unsigned"}


def cases():
    rng = Random(906731)
    for i, (a, b, pattern, h) in enumerate(
        product(STATES, STATES, ("XYZ", "XXZ", "XYY", "XYX", "XXX"), range(96))
    ):
        common = dict(
            patient=f"가상-FR-{i}",
            site=6700 + h % 17,
            episode=f"검토-FR-{h}",
            action=("scope", "sample", "echo", "ct")[(h // 4 + i) % 4],
        )
        c = dict(common, targets=sorted(set(pattern)), start=12, cutoff=1350)
        faults = (
            a,
            b,
            ("clean", "superseded", "artifact", "both", "unsigned", "withdrawn", "date", "both")[
                h % 8
            ],
        )
        full = []
        seen = []
        signed = []
        audit = []
        dates = []
        joint = []
        proofs = []
        for k, (target, kind) in enumerate(zip(pattern, faults)):
            chain = ("검사", "Record", "확인")[k]
            day = rng.randrange(20, 510)
            g = []
            for j, stage in enumerate(("performed", "reported", "reviewed")):
                day += rng.randrange(40, 155)
                g.append(
                    dict(
                        common,
                        chain=chain,
                        target=target,
                        key=f"{chain}-{h}-{j}",
                        kind=stage,
                        day=day,
                        known=day + rng.randrange(4, 14),
                        valid=True,
                        v=rng.randrange(50, 600),
                        parent=[g[-1]["key"], g[-1]["v"]] if j else None,
                    )
                )
            full.extend(g)
            seen.extend(g)
            proofs.append((target, tuple((x["key"], x["v"]) for x in g)))
            idx = (k + h // 4) % 3
            if kind == "early":
                idx = max(1, idx)
            if kind == "late":
                idx = min(1, idx)
            y = g[idx]
            if kind == "superseded":
                x = dict(y, v=rng.randrange(2, 35))
                seen.remove(y)
                seen.append(x)
                signed.append(("superseded", x, y))
            elif kind == "artifact":
                x = dict(y, valid=False)
                seen.append(x)
                signed.append(("artifact", x, y))
            elif kind == "withdrawn":
                seen.append(dict(y, v=y["v"] + 1, known=1250, valid=False))
            elif kind != "clean":
                x = dict(y, v=rng.randrange(1, 40))
                if kind != "clean":
                    x["day"] -= rng.randrange(1, 14)
                if kind != "date":
                    x["known"] += rng.randrange(1, 15)
                if kind == "early":
                    x["day"] = g[idx - 1]["known"] - 1
                if kind == "late":
                    x["known"] = g[idx + 1]["day"] + 1
                seen.remove(y)
                seen.append(x)
                audit.append((x, y))
                if kind != "clean":
                    dates.append((x, y))
                if kind in ("both", "split", "early", "late"):
                    joint.append((x, y))
        first = full.copy()
        retry = full.copy()
        for group in (seen, first, retry, signed, audit, dates, joint):
            rng.shuffle(group)
        if h % 8 == 0:
            retry.append(retry[0])
        held = {t for t, f in zip(pattern, faults) if f in HELD}
        safe = {p for p, f in zip(proofs, faults) if f == "clean" or p[0] not in held}
        conservative = {p for p, f in zip(proofs, faults) if f not in INVALID}
        yield [
            i,
            a + "-" + b,
            pattern,
            h,
        ], c, full, seen, first, retry, signed, audit, dates, joint, set(
            proofs
        ), safe, conservative
