"""In-memory development mutations. No frozen sources changed."""

import json, inspect
from . import policy, test_fragments as tests


def run():
    source = inspect.getsource(policy.reconcile)
    mutations = [
        ("stale", "role, key)", 'role, doc["binding"])'),
        ("role", "role, key)", 'doc["role"], key)'),
        ("duplicate", 'old[h]["key"] in keys', "False"),
        ("split", "return first, dict(", "return same\n        return first, dict("),
    ]
    caught = []
    original = tests.reconcile
    try:
        for mode, needle, replacement in mutations:
            assert source.count(needle) == 1
            env = vars(policy).copy()
            exec(source.replace(needle, replacement), env)
            tests.reconcile = env["reconcile"]
            try:
                if mode == "split":
                    tests.test_split()
                elif mode == "duplicate":
                    from pytest import MonkeyPatch

                    with MonkeyPatch.context() as patch:
                        tests.test_duplicate_rejected_before_projection(patch)
                else:
                    tests.test_refuse(mode)
            except AssertionError:
                caught.append(mode)
            else:
                raise AssertionError(mode)
    finally:
        tests.reconcile = original
    return caught


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(run()))
