"""Independent ledger recount without the reader, generator or shared scorer."""

import json
from pathlib import Path
from collections import Counter

root = Path(__file__).parent / "evidence"


def paths(items):
    keys = {json.dumps(x, separators=(",", ":")): x[0] for x in items}
    assert len(keys) == len(items)
    return keys


def audit():
    summary = json.loads((root / "summary.json").read_text())
    for study, count in (("historical", 384), ("fresh", 6144)):
        ids = set()
        counters = {k: Counter() for k in ("prior", "reissue", "adjudicated")}
        for line in (root / (study + ".jsonl")).open():
            r = json.loads(line)
            assert r["id"][0] not in ids
            ids.add(r["id"][0])
            gold = paths(r["truth"])
            last = set()
            for arm, k in zip(counters, ("prior", "reissue", "final"), strict=True):
                out = paths(r[k])
                assert last <= out.keys() <= gold.keys()
                last = set(out)
                counters[arm].update(
                    cases=1,
                    paths=len(gold),
                    targets=len(set(gold.values())),
                    retained=len(out),
                    withheld=len(gold) - len(out),
                    missed_targets=len(set(gold.values()) - set(out.values())),
                    flags=int(r["flag"]),
                )
            assert bool(r["receipt"]) == (r["final"] != r["prior"])
        assert len(ids) == count
        for arm, totals in counters.items():
            assert totals == Counter(summary[study]["arms"][arm])
        print(study, count, "verified")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    audit()
