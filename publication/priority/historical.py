"""Disjoint target-level causes, keeping contributing path labels."""

from collections import Counter, defaultdict
import csv, hashlib, json, sys
from pathlib import Path


def audit(file):
    pins = Path(__file__).parents[1] / "branches/evidence/LEDGERS.sha256"
    assert (
        hashlib.sha256(file.read_bytes()).hexdigest() + "  holds.csv"
        in pins.read_text().splitlines()
    )
    held = defaultdict(list)
    reasons = Counter()
    with file.open() as src:
        for row in csv.DictReader(src):
            reasons[row["reason"]] += 1
            if int(row["target_missed"]):
                held[row["history"], row["target"]].append(row["reason"])
    causes = Counter("+".join(sorted(v)) for v in held.values())
    assert sum(reasons.values()) == 63024 and len(held) == 36556
    # Hypothetical upper bound only. No provider calls or new decisions.
    potentially_resolvable = [
        v
        for v in held.values()
        if "unsigned" in v and set(v) <= {"unsigned", "connected"}
    ]
    return dict(
        required_approvals=dict(
            Counter(v.count("unsigned") for v in potentially_resolvable)
        ),
        if_all_missing_joint_approvals_were_valid=dict(
            max_targets=len(potentially_resolvable),
            max_paths=sum(map(len, potentially_resolvable)),
        ),
        paths=reasons,
        missed_targets=causes,
        total_targets=len(held),
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(audit(Path(sys.argv[1])), sort_keys=True))
