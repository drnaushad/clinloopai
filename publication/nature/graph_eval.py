"""Deterministic synthetic replay, including every prefix."""

from collections import Counter, defaultdict
import hashlib, json
from .graph import EvidenceGraph, controls, relational
from .reference import stream


def run():
    metrics = defaultdict(Counter)
    errors = defaultdict(Counter)
    witness = Counter()
    audits = Counter()
    ledger = hashlib.sha256()
    for case in stream():
        c, events, gold = case["context"], case["events"], case["gold"]
        g = EvidenceGraph(c)
        prefix = []
        for r in events:
            g.add(r)
            prefix.append(r)
            if g.snapshot()["supported"] != relational(c, prefix):
                raise ValueError("prefix divergence")
            audits["prefixes"] += 1
        rev = EvidenceGraph(c)
        for r in events[::-1]:
            rev.add(r)
            rev.add(r)
        if g.snapshot() != rev.snapshot() or g.paths != rev.paths:
            raise ValueError("replay divergence")
        snap = g.snapshot()
        if snap["clinical_use"]:
            raise ValueError("authority")
        audits["trajectories"] += 1
        audits["recomputed_buckets"] += g.recomputed
        audits["ambiguous_key_histories"] += int(bool(snap["unresolved_keys"]))
        for target, paths in g.paths.items():
            for path in paths:
                for fact in path:
                    retained = target in g.snapshot({fact})["supported"]
                    witness["alternative" if retained else "lost"] += 1
                    if retained != any(fact not in p for p in paths):
                        raise ValueError("counterfactual")
        results = controls(c, events)
        results["graph"] = snap["supported"]
        ledger.update(json.dumps([case, results, g.paths], sort_keys=True).encode())
        for arm, targets in results.items():
            m = metrics[arm]
            supported = targets == c["targets"]
            truth = gold == c["targets"]
            m[("t" if supported == truth else "f") + ("p" if supported else "n")] += 1
            m["wrong_target_sets"] += int(targets != gold)
            if targets != gold:
                errors[arm][case["family"]] += 1
    return dict(
        metrics=metrics,
        errors=errors,
        checks=audits,
        masked_facts=witness,
        ledger=ledger.hexdigest(),
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
