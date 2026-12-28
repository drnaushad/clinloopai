"""Ledger recount without the graph engine or case generator."""

import json
from pathlib import Path
from publication.bounds.ledger import fresh
from collections import Counter, defaultdict


def paths(rows):
    result = {(t, tuple(map(tuple, p))) for t, p in rows}
    assert len(result) == len(rows)
    return result


def check(root):
    summary = json.loads((root / "summary.json").read_text())
    original = {}
    with (root.parents[1] / "joint/evidence/fresh.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            if paths(row["truth"]) - paths(row["extra"]):
                original[row["id"][0]] = paths(row["extra"])
    assert len(original) == 10368
    for study, n in (("historical", 10368), ("fresh", 20736)):
        ids = set()
        hashes = set()
        totals = defaultdict(Counter)
        families = defaultdict(Counter)
        with (fresh() if study == "fresh" else (root / "historical.jsonl").open()) as stream:
            for line in stream:
                row = json.loads(line)
                i, f, *_ = row["id"]
                assert i not in ids and row["source"] not in hashes
                ids.add(i)
                hashes.add(row["source"])
                truth = paths(row["truth"])
                targets = {t for t, p in truth}
                last = set()
                if study == "historical":
                    assert paths(row["old"]) == original[i]
                for idx, arm in enumerate(("old", "split", "extra")):
                    current = paths(row[arm])
                    assert last <= current <= truth
                    if idx and current - last:
                        receipt = row["receipts"][idx - 1]
                        assert row["flag"] and receipt
                        for t, path in current - last:
                            keys = {k for k, v in path}
                            assert not keys.intersection(
                                receipt["blocked"]
                            ) and keys.intersection(receipt["cleared"])
                        assert set(row["holds"][idx]) < set(row["holds"][idx - 1])
                    last = current
                    withheld = len(truth - current)
                    missed = len(targets - {t for t, p in current})
                    totals[arm].update(
                        cases=1,
                        paths=len(truth),
                        targets=len(targets),
                        retained=len(current),
                        withheld=withheld,
                        missed_targets=missed,
                        flags=int(row["flag"]),
                    )
                    families[f].update(
                        {arm + "_withheld": withheld, arm + "_missed": missed}
                    )
        assert len(ids) == n and families == summary[study]["families"]
        for arm, counts in totals.items():
            assert counts == Counter(summary[study]["arms"][arm])
        if study == "historical":
            assert (
                ids == original.keys()
                and totals["old"]["withheld"] == 14400
                and totals["old"]["missed_targets"] == 9216
            )
        print(study, n, "verified")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    check(Path(__file__).parent / "evidence")
