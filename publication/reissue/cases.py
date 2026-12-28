"""Synthetic sources with separately scripted transport faults and dispositions."""

import csv, itertools, random
from pathlib import Path


def cases():
    rng = random.Random(20261230)
    with Path(__file__).with_name("design.csv").open() as f:
        specs = list(csv.DictReader(f))
    for n, (s, j, a, b, h) in enumerate(
        itertools.product(specs, range(3), range(2), range(2), range(32))
    ):
        family = s["family"]
        c = dict(
            site=10 + h % 5,
            patient=f"Fiction-연구-{n}",
            episode=f"Visit-{h}",
            action=("ct", "sample", "echo", "scope")[h % 4],
            targets=["L", "R"] if b else ["L"],
            start=1,
            cutoff=400,
        )

        def chain(prefix, target):
            day = rng.randrange(5, 140)
            group = []
            for k, kind in enumerate(("performed", "reported", "reviewed")):
                day += rng.randrange(9, 40)
                group.append(
                    dict(
                        site=c["site"],
                        patient=c["patient"],
                        episode=c["episode"],
                        action=c["action"],
                        target=target,
                        kind=kind,
                        chain=prefix,
                        key=f"{prefix}-{h}-{k}",
                        v=rng.randrange(5, 90),
                        day=day,
                        known=day + rng.randrange(8),
                        valid=True,
                        parent=[group[-1]["key"], group[-1]["v"]] if k else None,
                    )
                )
            return group

        main = chain("주", "L")
        rest = ([chain("alt", "L")] if a else []) + ([chain("부", "R")] if b else [])
        full = main + sum(rest, [])
        seen = full.copy()
        x = main[j]
        y = main[(j + 1) % 3]
        void = dict(x, valid=False)
        newer = dict(x, v=x["v"] + 1, known=360)
        disposition = []
        if family in (
            "gap",
            "double_gap",
            "both",
            "stale_after_gap",
            "incomplete_reissue",
        ):
            seen.remove(x)
        if family == "double_gap":
            seen.remove(y)
        if family in ("artifact", "both", "unresolved"):
            extra = dict(y, valid=False)
            seen.append(extra)
            if family != "unresolved":
                disposition.append(extra)
        if family == "future_void":
            seen.append(dict(newer, valid=False))
        if family == "withheld_void":
            full.append(dict(newer, valid=False))
        if family == "real_conflict":
            full.append(void)
        if family == "unknown":
            full.append(dict(x, v=None))
        if family == "new_episode":
            full.append(dict(newer, episode="Elsewhere"))
        if family == "different_target":
            full.append(dict(newer, target="R"))
        if family == "old_loss":
            full.append(dict(x, v=1, valid=False))
        if family == "stale_after_gap":
            seen.append(dict(x, v=1, valid=True))
        if family == "broken_link":
            main[1]["parent"][1] += 1
        renewed = full.copy()
        if family == "incomplete_reissue":
            renewed.remove(x)
        rng.shuffle(seen)
        rng.shuffle(renewed)

        def gold(col):
            return {
                (g[0]["target"], tuple((r["key"], r["v"]) for r in g))
                for g in rest + ([main] if int(s[col]) else [])
            }

        yield [n, family, j, a, b, h], c, full, seen, renewed, disposition, [
            gold(col) for col in ("truth", "prior", "reissue", "adjudicated")
        ]
