"""Report the full completed ledger even when a superiority assertion fails."""

from collections import Counter, defaultdict
from pathlib import Path
import json, sys


def recount(file):
    counts = defaultdict(Counter)
    groups = defaultdict(Counter)
    for i, line in enumerate(file.open()):
        row = json.loads(line)
        assert row["id"][0] == i
        layout = row["id"][2]
        base = row["results"]["base"]["paths"]
        for arm, rec in row["results"].items():
            paths = rec["paths"]
            n = len(paths)
            missed = len(set(layout) - {t for t, p in paths})
            counts[arm].update(
                cases=1,
                paths=3,
                targets=len(set(layout)),
                retained=n,
                withheld=3 - n,
                missed_targets=missed,
                flags=int(row["flag"]),
                requests=len(rec["requests"]),
                responses=sum(bool(r["response"]) for r in rec["requests"]),
                improved=int(sorted(base) != sorted(paths)),
            )
            groups[layout].update({arm + "_withheld": 3 - n, arm + "_missed": missed})
    assert i == 38399
    return dict(fresh=dict(arms=counts, families=groups))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(recount(Path(sys.argv[1])), indent=2, sort_keys=True))
