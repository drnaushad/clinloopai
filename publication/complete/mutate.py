"""Nonpersistent challenges on development examples only."""

import inspect, json
from . import policy, test_complete as tests


def run():
    original = tests.experiment
    detected = []
    try:
        for name, old, replacement, test in [
            ("skip_third", "replay(selected)", "replay(choice)", tests.test_complete),
            ("exceed_cap", "len(needed) > 3", "len(needed) > 4", tests.test_limit),
            (
                "ignore_timing",
                "if required and required.issubset(feasible):",
                "if required:",
                tests.test_late,
            ),
            ("repeat", "if (h, t) not in docs:", "if True:", tests.test_complete),
            (
                "stale",
                "or doc != expected",
                "",
                lambda: tests.test_incomplete("wrong_parent"),
            ),
            (
                "discard",
                "result = assess(args, opts, kw, updated)",
                "result = base",
                tests.test_tradeoff,
            ),
        ]:
            code = (
                inspect.getsource(policy.schedule)
                + "\n"
                + inspect.getsource(policy.experiment)
            )
            assert code.count(old) == 1
            env = vars(policy).copy()
            exec(code.replace(old, replacement), env)
            tests.experiment = env["experiment"]
            try:
                test()
            except AssertionError:
                detected.append(name)
            else:
                raise AssertionError(name)
    finally:
        tests.experiment = original
    return detected


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(run()))
