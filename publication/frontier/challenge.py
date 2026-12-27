"""Only in-memory changes to the new fictional algorithm."""

from pathlib import Path
import json
from publication.nature.reference import build
from .engine import FrontierGraph

FAULTS = {
    "stale_report": ('or report["v"] != v', "or False"),
    "stale_action": ('or action["v"] != rv', "or False"),
    "wrong_review_target": ('or report["target"] != review["target"]', "or False"),
    "wrong_action_target": ('or action["target"] != report["target"]', "or False"),
    "wrong_review_chain": ('or report["chain"] != review["chain"]', "or False"),
    "wrong_action_chain": ('or action["chain"] != report["chain"]', "or False"),
    "premature_review": ('or report["known"] > review["day"]', "or False"),
    "premature_report": ('or action["known"] > report["day"]', "or False"),
    "missing_ancestor_notification": ("self._notify(old)", "pass"),
    "lost_waiter": ("self._notify(report)", "pass"),
    "lost_sibling": (
        "self._children[ref] = {current, key}",
        "self._children[ref] = key",
    ),
    "stale_list": ("self._ordered.pop(bisect_left(self._ordered, t))", "pass"),
}


def run_case(cls, name):
    s = build(0, "intact", 0)
    g = cls(s["context"])
    a, b, d = [
        next(r for r in s["events"] if r["key"] == "A" + str(i)) for i in range(3)
    ]
    if name == "stale_report":
        d["parent"][1] += 1
    if name == "stale_action":
        b["parent"][1] += 1
    if name == "wrong_review_target":
        d["target"] = "B"
    if name == "wrong_action_target":
        a["target"] = "B"
    if name == "wrong_review_chain":
        d["chain"] = "unrelated"
    if name == "wrong_action_chain":
        a["chain"] = "unrelated"
    if name == "premature_review":
        b["known"] = d["day"] + 1
    if name == "premature_report":
        a["known"] = b["day"] + 1
    if name == "lost_waiter":
        events = [d, b, a]
    elif name == "lost_sibling":
        events = [d, dict(d, key="sibling"), a, b]
    else:
        events = [a, b, d]
    for r in events:
        g.add(r)
    if name in ("missing_ancestor_notification", "stale_list"):
        g.add(dict(a, v=2, valid=False))
    return [len(g.result()), sum(map(len, g.paths.values()))]


def run():
    source = Path(__file__).with_name("engine.py").read_text()
    results = {}
    for name, (before, after) in FAULTS.items():
        if source.count(before) != 1:
            raise ValueError(name)
        ns = {}
        exec(compile(source.replace(before, after), "research-only", "exec"), ns)
        expected = {"lost_sibling": [1, 2], "lost_waiter": [1, 1]}.get(name, [0, 0])
        original = run_case(FrontierGraph, name)
        altered = run_case(ns["FrontierGraph"], name)
        results[name] = dict(
            expected=expected,
            original=original,
            mutant=altered,
            detected=expected == original and altered != expected,
        )
    return results


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
