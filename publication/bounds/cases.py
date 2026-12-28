"""Independent three-chain factorial reference design."""

import random, itertools


def cases():
    rng = random.Random(918277)
    states = ("clean", "timed", "early", "late", "unsigned", "withdrawn")
    for i, (left, right, pattern, k) in enumerate(
        itertools.product(states, states, ("XYZ", "XXZ", "XYY"), range(192))
    ):
        common = dict(
            patient=f"모의-B-{i}",
            site=1000 + k % 13,
            episode=f"E{k}",
            action=("echo", "sample", "ct", "scope")[k % 4],
        )
        c = dict(common, start=10, cutoff=1200, targets=sorted(set(pattern)))
        faults = [left, right, "timed" if k % 2 else "clean"]
        full = []
        seen = []
        audit = []
        signed = []
        pending = []
        proofs = []
        for index, (target, fault) in enumerate(zip(pattern, faults)):
            chain = ("First", "검토", "Other")[index]
            step = (index + k // 2) % 3
            if fault == "early":
                step = max(step, 1)
            if fault == "late":
                step = min(step, 1)
            rows = []
            day = rng.randrange(40, 550)
            for j, kind in enumerate(("performed", "reported", "reviewed")):
                day += rng.randrange(35, 155)
                rows.append(
                    dict(
                        common,
                        chain=chain,
                        target=target,
                        kind=kind,
                        key=f"{chain}-{k}-{j}",
                        day=day,
                        known=day + rng.randrange(3, 9),
                        v=rng.randrange(40, 400),
                        valid=True,
                        parent=[rows[-1]["key"], rows[-1]["v"]] if j else None,
                    )
                )
            proofs.append((target, tuple((r["key"], r["v"]) for r in rows)))
            full.extend(rows)
            seen.extend(rows)
            y = rows[step]
            if fault == "withdrawn":
                seen.append(dict(y, known=1175, v=y["v"] + 1, valid=False))
            elif fault != "clean":
                old = dict(
                    y,
                    day=y["day"] - rng.randrange(1, 12),
                    known=y["known"] + rng.randrange(1, 10),
                    v=rng.randrange(1, 30),
                )
                if fault == "early":
                    old["day"] = rows[step - 1]["known"] - 1
                if fault == "late":
                    old["known"] = rows[step + 1]["day"] + 1
                seen.remove(y)
                seen.append(old)
                audit.append((old, y))
                (pending if fault == "unsigned" else signed).append((old, y))
        first = full.copy()
        retry = full.copy()
        for seq in (first, retry, seen, audit, signed):
            rng.shuffle(seq)
        if k % 7 == 0:
            seen.append(seen[0])

        def gold(isolate, supplied):
            good = {"timed", "clean"}
            if supplied:
                good.add("unsigned")
            held = {t for t, f in zip(pattern, faults) if f not in good}
            abort = not isolate and bool({"early", "late"}.intersection(faults))
            return {
                p
                for p, f in zip(proofs, faults)
                if f == "clean" or (not abort and p[0] not in held)
            }

        yield [
            i,
            left + "-" + right,
            pattern,
            k,
        ], c, full, seen, first, retry, [], audit, audit, signed, pending, [
            set(proofs),
            gold(False, False),
            gold(True, False),
            gold(True, True),
        ]
