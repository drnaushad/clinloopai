"""Generator and expected triples. Does not call the candidate."""

import csv, itertools, random
from pathlib import Path


def cases():
    rng = random.Random(20261228)
    specs = list(
        csv.DictReader(Path(__file__).with_name("design.csv").read_text().splitlines())
    )
    for index, (spec, stage, alt, other, j) in enumerate(
        itertools.product(specs, range(3), range(2), range(2), range(8))
    ):
        family = spec["family"]
        c = dict(
            site=11 + j,
            patient=f"F-{index:05}",
            episode=f"E{rng.randrange(5000)}",
            action=("sample", "ct", "echo", "scope")[j % 4],
            start=1,
            cutoff=180,
            targets=["A", "B"] if other else ["A"],
        )

        def chain(letter):
            day = rng.randrange(2, 70)
            version = rng.randrange(2, 12)
            group = letter + str(rng.randrange(1_000_000))
            target = "B" if letter == "B" else "A"
            rows = []
            for i, kind in enumerate(("performed", "reported", "reviewed")):
                day += rng.randint(4, 15)
                rows.append(
                    dict(
                        site=c["site"],
                        patient=c["patient"],
                        episode=c["episode"],
                        action=c["action"],
                        target=target,
                        chain=group,
                        kind=kind,
                        key=f"{group}-{i}",
                        v=version + i,
                        valid=True,
                        day=day,
                        known=day + rng.randrange(4),
                        parent=[rows[-1]["key"], version + i - 1] if i else None,
                    )
                )
            return rows

        main = chain("A")
        extra = ([chain("C")] if alt else []) + ([chain("B")] if other else [])

        def proof(group):
            return (group[0]["target"], tuple((r["key"], r["v"]) for r in group))

        def gold(field):
            return {proof(group) for group in extra} | (
                {proof(main)} if int(spec[field]) else set()
            )

        if family == "wrong_chain":
            main[stage]["chain"] = "unrelated"
        x = main[stage]
        rows = main + list(itertools.chain.from_iterable(extra))
        full = rows.copy()
        seen = rows.copy()
        void = dict(x, v=x["v"] + 1, valid=False, known=155)
        if family == "duplicate":
            seen.extend(rows)
        elif family == "withdrawn":
            full.append(void)
        elif family == "collision":
            full.append(dict(x, valid=False))
        elif family == "unversioned":
            full.append(dict(x, v=None))
        elif family == "redirected":
            full.append(dict(x, v=x["v"] + 1, target="B", known=158))
        elif family == "amended":
            full.append(dict(x, v=x["v"] + 1, chain="amended", known=159))
        elif family == "substituted":
            full[stage] = dict(x, valid=False)
        elif family == "missing":
            seen.pop(stage)
        elif family == "unneeded_old_loss":
            full.append(dict(x, v=1, valid=False))
        elif family == "extra_collision":
            seen.append(dict(x, valid=False))
        elif family == "known_void":
            full.append(void)
            seen.append(void)
        elif family == "two_omissions":
            y = main[(stage + 1) % 3]
            full.extend([void, dict(y, v=y["v"] + 3, valid=False, known=170)])
        elif family == "episode_change":
            full.append(dict(x, v=x["v"] + 1, episode="outside", known=160))
        elif family == "restored":
            prior = dict(x, v=1, valid=False, known=x["day"])
            full.insert(0, prior)
            seen.append(prior)
        elif family not in ("intact", "wrong_chain"):
            raise ValueError(family)
        rng.shuffle(seen)
        yield [index, family, stage, alt, other, j], c, full, seen, [
            gold(k) for k in ("source", "visible", "kept")
        ], int(spec["affected"])
