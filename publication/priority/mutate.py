"""Isolated policy mutations, never applied to benchmark code."""

import inspect, json
from . import policy, test_plan


def run():
    cases = [
        (
            "ignore_connected",
            "and not keys & blocked",
            "",
            test_plan.test_connected_skip,
        ),
        (
            "skip_time",
            "if joint_pair(old[h], new[t], rows, start):",
            "if True:",
            test_plan.test_wrong_timeline,
        ),
        (
            "ignore_target",
            "len({p[0] for p in gain} - known)",
            "0",
            test_plan.test_prioritize_target,
        ),
        (
            "no_reassessment",
            "result = assess(args, opts, kw, revised)",
            "result = base",
            test_plan.test_reassessment,
        ),
        ("repeat_request", "if choice in cache:", "if False:", test_plan.test_pinned),
    ]
    caught = []
    original = test_plan.compare
    try:
        for name, old, new, test in cases:
            env = vars(policy).copy()
            src = (
                inspect.getsource(policy.select)
                + "\n"
                + inspect.getsource(policy.compare)
            )
            assert src.count(old) == 1
            exec(src.replace(old, new), env)
            test_plan.compare = env["compare"]
            try:
                test()
            except AssertionError:
                caught.append(name)
            else:
                raise AssertionError(name)
    finally:
        test_plan.compare = original
    return caught


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(run()))
