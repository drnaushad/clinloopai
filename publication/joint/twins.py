"""Chronology stress test only. Keep links fixed and vary observed time fields."""

from pathlib import Path
from collections import Counter
import json
from .recount import paths
from .cases import cases
from publication.transfer.experiment import evaluate


def main():
    totals = Counter()
    with Path(__file__).with_name("evidence").joinpath("fresh.jsonl").open() as f:
        for line, (i, c, full, seen, q, r, d, audit, dates, joint, _) in zip(
            f, cases(), strict=True
        ):
            row = json.loads(line)
            assert i == row["id"]
            gained = paths(row["extra"]) - paths(row["old"])
            if not gained:
                continue
            # Latest known time and earliest child date yield the strictest
            # inequalities across the observed alternatives for each edge.
            worst = {x["key"]: x.copy() for x in full}
            assert len(worst) == len(full)
            for x, y in audit:
                z = worst[y["key"]]
                z["day"] = min(x["day"], z["day"])
                z["known"] = max(x["known"], z["known"])
            support = evaluate(c, list(worst.values()))
            assert gained <= support
            totals.update(
                histories=1,
                gained=len(gained),
                unsupported=len(gained - support),
                chronology_invalidated=len(paths(row["truth"]) - support),
            )
    assert totals["gained"] > 0
    print(json.dumps(totals, sort_keys=True))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    main()
