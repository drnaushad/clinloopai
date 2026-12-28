"""Ledger-only check. Independent of case generators and graph scoring."""

import json
from collections import Counter, defaultdict
from pathlib import Path


def paths(items):
    result = {(t, tuple(map(tuple, p))) for t, p in items}
    assert len(result) == len(items)
    return result


def check(root):
    summary = json.loads((root / "summary.json").read_text())
    for name, count in (("historical", 1536), ("fresh", 8640)):
        totals = defaultdict(Counter)
        groups = defaultdict(Counter)
        ids = set()
        hashes = set()
        for line in (root / (name + ".jsonl")).open():
            r = json.loads(line)
            i, family, *_ = r["id"]
            assert i not in ids and r["source"] not in hashes
            hashes.add(r["source"])
            ids.add(i)
            truth = paths(r["truth"])
            last = set()
            for arm in ("baseline", "retry", "verified"):
                current = paths(r[arm])
                assert last <= current <= truth
                last = current
                targets = {t for t, p in truth}
                missed = len(targets - {t for t, p in current})
                withheld = len(truth - current)
                totals[arm].update(
                    cases=1,
                    flags=int(r["flag"]),
                    retained=len(current),
                    paths=len(truth),
                    targets=len(targets),
                    missed_targets=missed,
                    withheld=withheld,
                )
                groups[family].update(
                    {arm + "_missed": missed, arm + "_withheld": withheld}
                )
            assert bool(r["receipt"]) == bool(last - paths(r["baseline"]))
            if r["receipt"]:
                assert r["flag"] and not r["blocked"] and r["receipt"]["epoch"] == 5
        assert len(ids) == count
        assert groups == summary[name]["families"]
        for arm, values in totals.items():
            assert values == Counter(summary[name]["arms"][arm])
        print(name, count, "verified")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    check(Path(__file__).parent / "evidence")
