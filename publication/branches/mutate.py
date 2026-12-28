"""Exercise controlled policy faults in memory against development examples."""

from inspect import getsource
import json
from . import policy, test_branches as tests


def run():
    cases = [
        ("late", "ok = joint_pair(x, y, rows, start)", "ok = True"),
        (
            "missing",
            'ok = "known" not in fields and date_pair(x, y, rows, start)',
            "ok = True",
        ),
        (
            "stale",
            "receipt(fn, scope, role, key)",
            'receipt(fn, scope, role, fn(scope)["binding"])',
        ),
        ("overlap", "if k in trail:", "if False:"),
        ("propagation", "or keys & blocked", "or keys & pending"),
        ("lost", "if not gained:", "if True:"),
    ]
    caught = []
    orig = tests.review
    try:
        for mode, old, new in cases:
            source = getsource(policy.verify_root) + "\n" + getsource(policy.review)
            assert source.count(old) == 1
            env = vars(policy).copy()
            exec(source.replace(old, new), env)
            tests.review = env["review"]
            try:
                if mode == "lost":
                    tests.test_recovery()
                elif mode == "overlap":
                    tests.test_snapshot()
                else:
                    tests.test_block("missing" if mode == "propagation" else mode)
            except AssertionError:
                caught.append(mode)
            else:
                raise AssertionError(mode)
    finally:
        tests.review = orig
    return caught


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(run()))
