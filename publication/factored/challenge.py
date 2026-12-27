from pathlib import Path
import json
from publication.frontier.challenge import FAULTS, run_case
from .engine import FactoredGraph

import re

faults = {
    name: (re.sub(r'\["([a-z]+)"\]', lambda m: "[" + m[1].upper() + "]", before), after)
    for name, (before, after) in list(FAULTS.items())[:8]
}
faults.update(
    missing_ancestor_notification=("self._notify(old, key, True)", "pass"),
    lost_waiter=("self._notify(child, key, removing)", "pass"),
    lost_sibling=(
        "self._leaves[t] = sorted((entry, proof))",
        "self._leaves[t] = [entry]",
    ),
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
        original = run_case(FactoredGraph, name)
        altered = run_case(ns["FactoredGraph"], name)
        results[name] = dict(
            expected=expected,
            original=original,
            mutant=altered,
            detected=expected == original and altered != expected,
        )
    return results


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
