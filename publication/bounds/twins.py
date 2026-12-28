"""Replay strict timing bounds and treat every visible later withdrawal as genuine."""

from pathlib import Path
from collections import Counter
import json
from .recount import paths
from .cases import cases
from publication.transfer.experiment import evaluate


def main():
    totals = Counter()
    with Path(__file__).with_name("evidence").joinpath("fresh.jsonl").open() as f:
        for line, (i, c, full, seen, q, r, d, audit, *_) in zip(
            f, cases(), strict=True
        ):
            row = json.loads(line)
            assert i == row["id"]
            worst = {x["key"]: x.copy() for x in full}
            assert len(worst) == len(full)
            for x, y in audit:
                z = worst[y["key"]]
                z["day"] = min(x["day"], z["day"])
                z["known"] = max(x["known"], z["known"])
                assert max(x["day"], y["day"]) <= min(x["known"], y["known"])
            withdrawn = [x for x in seen if not x["valid"]]
            reference = evaluate(c, list(worst.values()) + withdrawn)
            claimed = paths(row["extra"])
            assert claimed <= reference
            totals.update(
                histories=1,
                withdrawal_histories=int(bool(withdrawn)),
                new_paths=len(claimed - paths(row["old"])),
                unsupported=len(claimed - reference),
                invalidated=len(paths(row["truth"]) - reference),
                still_held=len(reference - claimed),
            )
    assert totals["histories"] == 20736
    print(json.dumps(totals, sort_keys=True))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    main()
