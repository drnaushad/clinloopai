from pathlib import Path
import json
from publication.frontier.challenge import FAULTS, run_case
from .engine import CompactGraph

faults = {k: v for k, v in FAULTS.items() if k != "stale_list"}
faults.update(
    lost_waiter=("self._notify(child)", "pass"),
    lost_sibling=("index[parent] = {current, child}", "index[parent] = child"),
    stale_list=("self._hit(t, False)", "pass"),
)


def run():
    source = Path(__file__).with_name("engine.py").read_text()
    results = {}
    for name, (before, after) in faults.items():
        if source.count(before) != 1:
            raise ValueError(name)
        ns = {}
        exec(compile(source.replace(before, after), "research-only", "exec"), ns)
        expected = {"lost_sibling": [1, 2], "lost_waiter": [1, 1]}.get(name, [0, 0])
        original = run_case(CompactGraph, name)
        altered = run_case(ns["CompactGraph"], name)
        results[name] = dict(
            expected=expected,
            original=original,
            mutant=altered,
            detected=expected == original and altered != expected,
        )
    return results


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
