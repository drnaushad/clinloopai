"""Paired fictional source and transport events. No reader imports."""

from pathlib import Path
import random, itertools, csv


def cases():
    rng = random.Random(84732)
    with Path(__file__).with_name("design.csv").open() as f:
        families = list(csv.DictReader(f))
    for n, (s, j, a, b, h) in enumerate(
        itertools.product(families, range(3), range(2), range(2), range(40))
    ):
        name = s["family"]
        subject = dict(
            site=41 + h % 7,
            patient=f"연구-RV-{n}",
            episode=f"V-{h}",
            action=("echo", "ct", "scope", "sample")[h % 4],
        )
        c = dict(subject, start=1, cutoff=600, targets=["T1", "T2"] if b else ["T1"])

        def group(chain, target):
            day = rng.randrange(3, 200)
            g = []
            for k, kind in enumerate(("performed", "reported", "reviewed")):
                day += rng.randrange(12, 65)
                g.append(
                    dict(
                        subject,
                        kind=kind,
                        key=f"{chain}-{k}-{h}",
                        chain=chain,
                        target=target,
                        day=day,
                        known=day + rng.randrange(11),
                        v=rng.randrange(10, 200),
                        parent=[g[-1]["key"], g[-1]["v"]] if g else None,
                        valid=True,
                    )
                )
            return g

        main = group("경로", "T1")
        others = ([group("parallel", "T1")] if a else []) + (
            [group("별도", "T2")] if b else []
        )
        full = main + sum(others, [])
        seen = full.copy()
        first = full.copy()
        x, y = main[j], main[(j + 1) % 3]
        later = dict(x, v=x["v"] + 1, known=555)
        decisions = []
        if name in (
            "missing_retry",
            "two_missing",
            "still_incomplete",
            "recovered_before",
        ):
            seen.remove(x)
            if name != "recovered_before":
                first.remove(x)
            if name == "two_missing":
                seen.remove(y)
                first.remove(y)
        if name in (
            "archived",
            "archive_unsigned",
            "archive_changed",
            "multiple_faults",
        ):
            seen.remove(x)
            prior = dict(x, v=rng.randrange(1, 10))
            if name == "archive_changed":
                prior["day"] -= 1
            seen.append(prior)
            if name != "archive_unsigned":
                decisions.append(("superseded", prior, x))
        if name in ("collision_decided", "collision_pending", "multiple_faults"):
            extra = dict(y, valid=False)
            seen.append(extra)
            if name != "collision_pending":
                decisions.append(("artifact", extra, y))
        if name == "later_withdrawal":
            seen.append(dict(later, valid=False))
        if name == "source_void":
            full.append(dict(later, valid=False))
        if name == "source_fork":
            full.append(dict(x, valid=False))
        if name == "unknown_version":
            full.append(dict(x, v=None))
        if name == "wrong_episode":
            full.append(dict(later, episode="Other"))
        if name == "retargeted":
            full.append(dict(later, target="T2"))
        if name == "broken_reference":
            main[2]["parent"][1] += 5
        if len(full) > len(main) + 3 * len(others):
            first = full.copy()
        retry = first.copy() if name == "still_incomplete" else full.copy()
        if h % 3 == 0:
            retry.append(retry[-1])
        for seq in seen, first, retry:
            rng.shuffle(seq)

        def gold(k):
            return {
                (g[0]["target"], tuple((e["key"], e["v"]) for e in g))
                for g in others + ([main] if int(s[k]) else [])
            }

        yield [n, name, j, a, b, h], c, full, seen, first, retry, decisions, [
            gold(k) for k in ("truth", "baseline", "retry", "verified")
        ]
