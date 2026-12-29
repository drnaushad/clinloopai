"""Disjoint target-level causes, keeping contributing path labels."""

from collections import Counter, defaultdict
import csv, hashlib, json, sys
from pathlib import Path


def audit(file):
    pins = Path(__file__).parents[1] / "priority/evidence/LEDGERS.sha256"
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
    assert sum(reasons.values()) == 63244 and len(held) == 36292
    # Hypothetical upper bound only. No provider calls or new decisions.
    potentially_resolvable = [
        v
        for v in held.values()
        if "unsigned" in v and set(v) <= {"unsigned", "connected"}
    ]
    swaps = Counter()
    missing = Counter()
    raw = file.with_name("previous.jsonl")
    assert (
        hashlib.sha256(raw.read_bytes()).hexdigest() + "  fresh.jsonl"
        in pins.read_text().splitlines()
    )
    with raw.open() as src:
        for line in src:
            row = json.loads(line)
            i, _, layout, _ = row["id"]
            fifo, graph = (row["results"][k] for k in ("prior", "candidate"))
            ft, gt = ({t for t, _ in r["paths"]} for r in (fifo, graph))
            if ft - gt:
                assert (
                    len(ft) == len(gt) == 1
                    and len(fifo["paths"]) == 1
                    and len(graph["paths"]) == 2
                )
                swaps[layout] += 1
            req = graph["request"]
            for t, p in row["results"]["first"]["paths"]:
                assert [t, p] in graph["paths"]
            missing[str(i)] = (
                "no_request"
                if not req
                else "response" if req["response"] else "unavailable"
            )
    assert sum(swaps.values()) == 195 and len(missing) == 35840
    return dict(
        swaps=swaps,
        missed_by_history_response=Counter(missing[i] for i, t in held),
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
