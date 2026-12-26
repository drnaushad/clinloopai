"""In-memory changes to this experiment alone. Preserve all original files."""

from pathlib import Path
import json
from .reference import build

FAULTS = {
    "wrong_site": ("for k in PARTITION)", 'for k in ("patient",))'),
    "wrong_patient": ("for k in PARTITION)", 'for k in ("site",))'),
    "wrong_episode": (
        "all(new[k] == self.c[k] for k in LINK)",
        'new["action"] == self.c["action"]',
    ),
    "wrong_action": (
        "all(new[k] == self.c[k] for k in LINK)",
        'new["episode"] == self.c["episode"]',
    ),
    "replaced": ('or parent["v"] != v', "or False"),
    "out_of_order": ('or parent["known"] > r["day"]', "or False"),
    "same_target_wrong_specimen": ('or parent["chain"] != r["chain"]', "or False"),
    "future_void": ('and r["known"] <= c["cutoff"]', "and True"),
    "withdrawn": ('and new["valid"]', "and True"),
    "pre_index": ('and new["day"] >= self.c["start"]', "and True"),
    "alternative": (
        "if any(remove.isdisjoint(p) for p in paths)",
        "if paths and all(remove.isdisjoint(p) for p in paths)",
    ),
}


def run(isolate=True):
    from .graph import EvidenceGraph

    text = Path(__file__).with_name("graph.py").read_text()
    outcomes = {}
    for f, (token, repl) in FAULTS.items():
        if text.count(token) != 1:
            raise ValueError("changed mutation anchor")
        ns = {}
        exec(compile(text.replace(token, repl), "synthetic-test-only", "exec"), ns)
        s = build(0, f, 2 if f == "alternative" else 0)

        # Additional development probes remove redundant defenses one at a time.
        if isolate and f == "replaced":
            for row in s["events"]:
                if row["key"] == "B1" and row["v"] == 2:
                    row["known"] = s["context"]["start"] + 4
        if isolate and f == "withdrawn":
            s["events"] = [x for x in s["events"] if x["v"] == 1]
            next(r for r in s["events"] if r["key"] == "B2")["valid"] = False

        def evaluate(cls):
            g = cls(s["context"])
            for r in s["events"]:
                g.add(r)
            return g.snapshot({("A0", 1)} if f == "alternative" else set())["supported"]

        baseline = evaluate(EvidenceGraph)
        altered = evaluate(ns["EvidenceGraph"])
        outcomes[f] = dict(
            original=baseline,
            mutation=altered,
            detected=baseline == s["gold"] and baseline != altered,
        )
    return outcomes


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
