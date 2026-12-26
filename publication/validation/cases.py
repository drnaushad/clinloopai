"""Generated scenarios and expected support. No reader or graph imports."""

import random

PATTERNS = (
    "intact",
    "revision_confirmed",
    "future_retraction",
    "reinstated",
    "duplicate",
    "misdirected",
    "wrong_site",
    "wrong_patient",
    "later_review",
    "amended_report",
    "retracted",
    "ambiguous",
    "unknown_version",
    "wrong_episode",
    "wrong_action",
    "missing",
    "same_target_different_path",
    "wrong_parent",
    "predated",
    "moved_target",
)
GOOD = set(PATTERNS[:5])


def generate(seed, count=None):
    rng = random.Random(660019 + seed)
    targets = [f"t{i}" for i in range(count or 1 + seed % 6)]
    day = rng.randrange(10, 400)
    c = dict(
        site=seed % 7,
        patient=str(seed % 19),
        episode=f"e{seed%5}",
        action=f"action{seed%9}",
        start=day,
        cutoff=day + rng.randrange(15, 50),
        targets=targets,
    )
    rows = []
    expected = set()
    patterns = []
    for t in targets:
        for j in range(rng.randint(1, 3)):
            # Enumerate all pattern types with random combinations across targets.
            f = rng.choice(PATTERNS)
            patterns.append(f)
            if f in GOOD:
                expected.add(t)
            path = t + "-" + str(j)
            v = rng.randint(2, 30)
            x = day + rng.randint(0, 3)
            a, b, d = [
                dict(
                    site=c["site"],
                    patient=c["patient"],
                    episode=c["episode"],
                    action=c["action"],
                    target=t,
                    chain=path,
                    kind=kind,
                    key=path + str(i),
                    v=v,
                    day=x + 2 * i,
                    known=x + 2 * i + 1,
                    valid=True,
                    parent=[path + str(i - 1), v] if i else None,
                )
                for i, kind in enumerate(("performed", "reported", "reviewed"))
            ]
            if f == "revision_confirmed":
                rows.append(dict(b, v=v + 1, known=x + 4))
                d["parent"][1] += 1
            elif f == "future_retraction":
                rows.append(dict(a, v=v + 1, valid=False, known=c["cutoff"] + 1))
            elif f == "reinstated":
                rows.extend(
                    [
                        dict(d, v=v + 1, valid=False, known=x + 7),
                        dict(d, v=v + 2, known=x + 10),
                    ]
                )
            elif f == "duplicate":
                rows.append(dict(b))
            elif f == "misdirected":
                d["target"] = None
            elif f == "wrong_site":
                b["site"] += 1
            elif f == "wrong_patient":
                a["patient"] = "foreign"
            elif f == "later_review":
                d["known"] = c["cutoff"] + 1
            elif f == "amended_report":
                rows.append(dict(b, v=v + 1, known=x + 4))
            elif f == "retracted":
                rows.append(dict(d, v=v + 1, valid=False, known=x + 7))
            elif f == "ambiguous":
                rows.append(dict(a, chain="conflict"))
            elif f == "unknown_version":
                rows.append(dict(a, v=None))
            elif f == "wrong_episode":
                b["episode"] = "other"
            elif f == "wrong_action":
                a["action"] = "other"
            elif f == "same_target_different_path":
                b["chain"] = "parallel"
            elif f == "wrong_parent":
                d["parent"][0] = "different"
            elif f == "predated":
                a["day"] = day - 1
            elif f == "moved_target":
                rows.append(
                    dict(
                        a,
                        v=v + 1,
                        target=rng.choice([q for q in targets if q != t] or ["other"]),
                        known=x + 2,
                    )
                )
            rows.extend((a, d) if f == "missing" else (a, b, d))
    rng.shuffle(rows)
    return c, rows, sorted(expected), patterns
