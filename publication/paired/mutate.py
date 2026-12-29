"""Development-only faults on an isolated in-memory copy."""

import inspect, json
from . import policy, test_paired as tests


def run():
    variants = [
        ("single_only", "range(3)", "range(2)", tests.test_joint),
        ("drop_identity", "reserve.issubset(s)", "True", tests.test_three_way),
        (
            "partial",
            "req.issubset(choice)",
            "bool(req.intersection(choice))",
            tests.test_three_way,
        ),
        ("allow_stale", "or doc != expected", "", lambda: tests.test_partial("stale")),
        ("repeat", "if (h, t) not in docs:", "if True:", tests.test_budget),
        (
            "omit_replay",
            "result = assess(args, opts, kw, updated)",
            "result = base",
            tests.test_joint,
        ),
    ]
    orig = tests.experiment
    killed = []
    try:
        for name, needle, replacement, challenge in variants:
            src = (
                inspect.getsource(policy.schedule)
                + "\n"
                + inspect.getsource(policy.experiment)
            )
            assert src.count(needle) == 1
            env = vars(policy).copy()
            exec(src.replace(needle, replacement), env)
            tests.experiment = env["experiment"]
            try:
                challenge()
            except AssertionError:
                killed.append(name)
            else:
                raise AssertionError(name)
    finally:
        tests.experiment = orig
    return killed


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(run()))
