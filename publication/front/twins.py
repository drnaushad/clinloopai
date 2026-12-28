"""Reconstruct dependency and timing holds from actual synthetic rows."""

from pathlib import Path
import json
from collections import Counter
from .run import cases, history
from .recount import paths, targets
from publication.transfer.experiment import evaluate


def challenge(root, study, stream):
    totals = Counter()
    with (root / (study + ".jsonl")).open() as f:
        for line, (i, c, full, seen, q, r, audit, dates, joint, *_) in zip(
            f, stream, strict=True
        ):
            row = json.loads(line)
            assert i == row["id"]
            worst = {x["key"]: x.copy() for x in full}
            assert len(worst) == len(full)
            unsigned = set()
            for x, y in audit:
                z = worst[y["key"]]
                z["day"] = min(x["day"], z["day"])
                z["known"] = max(x["known"], z["known"])
                assert max(x["day"], y["day"]) <= min(x["known"], y["known"])
                if (
                    x["day"] != y["day"]
                    and x["known"] != y["known"]
                    and (x, y) not in joint
                ):
                    unsigned.add(y["key"])
            withdrawn = [x for x in seen if not x["valid"]]
            possible = evaluate(c, list(worst.values()) + withdrawn)
            assert possible == paths(row["stress"])
            truth, cap, got = [paths(row[k]) for k in ("truth", "ceiling", "candidate")]
            lacking = {p for p in possible if any(k in unsigned for k, v in p[1])}
            assert got <= cap <= possible - lacking
            linked = possible - lacking - cap
            causes = truth - possible | lacking
            assert targets(linked) <= targets(causes)
            totals.update(
                histories=1,
                withdrawal_histories=int(bool(withdrawn)),
                withdrawal_paths=len({x["key"] for x in withdrawn}),
                invalid_timing_or_withdrawal=len(truth - possible),
                missing_decision=len(lacking),
                linked=len(linked),
                eligible_withheld=len(cap - got),
                stress_target_loss=len(targets(truth) - targets(possible)),
                remaining_stress_target_gap=len(targets(possible) - targets(got)),
                unsafe=len(got - possible),
            )
    return totals


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    import sys

    root = Path(sys.argv[1])
    print(
        json.dumps(
            {
                study: challenge(root, study, stream())
                for study, stream in (("historical", history), ("fresh", cases))
            },
            sort_keys=True,
        )
    )
