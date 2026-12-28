"""Counterfactual genuine withdrawals under otherwise identical observations."""

from collections import Counter
import json
from pathlib import Path
from .cases import cases
from .recount import paths
from publication.transfer.experiment import evaluate


def check():
    result = Counter()
    with Path(__file__).with_name("evidence").joinpath("fresh.jsonl").open() as f:
        for line, (i, c, full, seen, *_) in zip(f, cases(), strict=True):
            row = json.loads(line)
            assert i == row["id"]
            if i[1] not in (
                "dual",
                "dual_artifact",
                "dual_parent",
                "dual_retarget",
                "dual_pending",
                "withdrawal",
            ):
                continue
            hidden = [
                x for x in seen if not x["valid"] and x["key"] == full[i[2]]["key"]
            ]
            assert hidden
            true = evaluate(c, full + hidden)
            possible = paths(row["truth"])
            assert len(possible - true) == 1
            assert paths(row["audit"]) <= true
            result.update(
                pairs=1,
                invalid_if_ignored=len(possible - true),
                unsafe=len(paths(row["audit"]) - true),
                retained_with_same_observations=len(
                    paths(row["component"]) - paths(row["prior"])
                ),
                still_withheld=len(true - paths(row["audit"])),
            )
    assert result["pairs"] == 5184
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    check()
