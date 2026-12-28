"""Each mutation must violate an explicit disjointness or trust test."""

from pathlib import Path
import json
from . import test_scoped as tests


def run():
    src = Path(__file__).with_name("policy.py").read_text()
    original = tests.compare
    killed = []
    for snippet, replacement, test, case in [
        ('("target", row["target"]),', "", tests.test_no_bridge, "target"),
        ('("chain", row["chain"]),', "", tests.test_no_bridge, "chain"),
        ('if row["parent"]:', "if False:", tests.test_no_bridge, "parent"),
        ('or cert["binding"] != token', "", tests.test_reject, "receipt"),
        ('or cert["role"] != role', "", tests.test_reject, "role"),
        (
            'if digest(custody["prior"]) != digest(current):',
            "if False:",
            tests.test_reject,
            "rollback",
        ),
    ]:
        test(case)
        if src.count(snippet) != 1:
            raise ValueError(snippet)
        env = {}
        exec(src.replace(snippet, replacement), env)
        tests.compare = env["compare"]
        try:
            test(case)
        except AssertionError:
            killed.append(case)
        else:
            raise ValueError(case)
        finally:
            tests.compare = original
    print(json.dumps(dict(killed=killed)))


if __name__ == "__main__":
    run()
