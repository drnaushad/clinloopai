"""Independent of policy. Generated labels follow the locked family specification."""

import csv, itertools, random
from pathlib import Path


def cases():
    rng = random.Random(20261229)
    with Path(__file__).with_name("design.csv").open() as f:
        specs = list(csv.DictReader(f))
    for i, (s, j, alt, other, h) in enumerate(
        itertools.product(specs, range(3), range(2), range(2), range(16))
    ):
        family = s["family"]
        c = dict(
            site=h % 3 + 1,
            patient=f"가상-{i}",
            episode=f"EP{h}",
            action=("scope", "ct", "echo", "sample")[h % 4],
            start=1,
            cutoff=365,
            targets=["A", "B"] if other else ["A"],
        )

        def chain(prefix, target):
            day = rng.randrange(3, 150)
            group = []
            for k, kind in enumerate(("performed", "reported", "reviewed")):
                day += rng.randrange(8, 25)
                group.append(
                    dict(
                        site=c["site"],
                        patient=c["patient"],
                        episode=c["episode"],
                        action=c["action"],
                        kind=kind,
                        key=f"{prefix}-{k}",
                        chain=prefix,
                        target=target,
                        v=rng.randrange(4, 50),
                        valid=True,
                        day=day,
                        known=day + rng.randrange(7),
                        parent=[group[-1]["key"], group[-1]["v"]] if group else None,
                    )
                )
            return group

        a = chain("X", "A")
        rest = ([chain("Y", "A")] if alt else []) + ([chain("Z", "B")] if other else [])
        if family == "wrong_chain":
            a[j]["chain"] = "outside"
        if family == "late_valid_alternative":
            a[2]["known"] = c["cutoff"]
            rest.append(chain("W", "A"))
        x = a[j]
        y = a[(j + 1) % 3]
        full = a + sum(rest, [])
        seen = full.copy()
        newer = dict(x, v=x["v"] + 1, known=321)
        void = dict(newer, valid=False)
        stale = dict(x, v=1, valid=False)
        if family == "withdrawn":
            full.append(void)
        elif family == "collision":
            full.append(dict(x, valid=False))
        elif family == "unversioned":
            full.append(dict(x, v=None))
        elif family == "redirected":
            full.append(dict(newer, target="B"))
        elif family == "amended":
            full.append(dict(newer, chain="changed"))
        elif family == "substituted":
            full[j] = dict(x, valid=False)
        elif family == "missing":
            seen.pop(j)
        elif family == "unneeded_old_loss":
            full.append(stale)
        elif family == "extra_collision":
            seen.append(dict(x, valid=False))
        elif family == "known_void":
            full.append(void)
            seen.append(void)
        elif family == "two_omissions":
            full.extend([void, dict(y, v=y["v"] + 1, valid=False)])
        elif family == "episode_change":
            full.append(dict(newer, episode="other"))
        elif family == "restored":
            full.insert(0, stale)
            seen.append(stale)
        elif family == "two_older":
            full.extend([stale, dict(x, v=2), dict(y, v=1, valid=False)])
        elif family == "old_and_void":
            full.extend([void, dict(y, v=1, valid=False)])
        elif family == "lost_same_revision_valid_conflict":
            full.append(dict(x, known=x["known"] + 1))
        elif family == "duplicate":
            seen.extend(seen[:2])
        elif family not in ("wrong_chain", "intact", "late_valid_alternative"):
            raise ValueError(family)
        rng.shuffle(seen)

        def gold(column):
            return {
                (g[0]["target"], tuple((r["key"], r["v"]) for r in g))
                for g in rest + ([a] if int(s[column]) else [])
            }

        yield [i, family, j, alt, other, h], c, full, seen, [
            gold(k) for k in ("source", "visible", "kept", "repaired")
        ], int(s["affected"])
