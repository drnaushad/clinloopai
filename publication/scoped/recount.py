"""Independent path recount, including quarantine and receipt integrity."""

from collections import Counter, defaultdict
from pathlib import Path
import json


def paths(items):
    result = {(t, tuple(map(tuple, p))) for t, p in items}
    assert len(result) == len(items)
    return result


def check(root):
    summary = json.loads((root / "summary.json").read_text())
    for name, count in (("historical", 2400), ("fresh", 10752)):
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
            for arm in ("baseline", "scoped", "additional"):
                current = paths(r[arm])
                assert last <= current <= truth
                if arm != "baseline":
                    receipt = r["receipt" if arm == "scoped" else "extra_receipt"]
                    assert bool(receipt) == bool(current - last)
                    if receipt and arm == "scoped":
                        assert r["flag"] and set(receipt["disputed"]) <= set(
                            r["blocked"]
                        )
                        for t, path in current - last:
                            keys = {key for key, v in path}
                            assert not keys.intersection(
                                receipt["blocked"]
                            ) and keys.intersection(receipt["restored"])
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
        assert len(ids) == count and groups == summary[name]["families"]
        for arm, totals_arm in totals.items():
            assert totals_arm == Counter(summary[name]["arms"][arm])
        print(name, count, "verified")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    check(Path(__file__).parent / "evidence")
