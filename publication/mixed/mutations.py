"""Single-control perturbations using synthetic development examples."""

import json
from pathlib import Path
from . import test_mixed as tests


def run():
    source = Path(__file__).with_name("policy.py").read_text()
    original = tests.evaluate_packet
    killed = []
    for text, new, test, case in [
        ("or keys & blocked", "", tests.test_hold, "same"),
        ("tag != action", "False", tests.test_evidence, "wrong_action"),
        ("or h in reviewed[level]", "", tests.test_evidence, "duplicate"),
        ("or pairs[h] != t", "", tests.test_evidence, "foreign"),
        (
            "h in reviewed[2] and joint_pair",
            "joint_pair",
            tests.test_evidence,
            "missing",
        ),
        ("joint_pair(x, y, rows, start)", "True", tests.test_hold, "early"),
    ]:
        test(case)
        if source.count(text) != 1:
            raise ValueError(text)
        env = {}
        exec(source.replace(text, new), env)
        tests.evaluate_packet = env["evaluate_packet"]
        try:
            test(case)
        except AssertionError:
            killed.append(case)
        else:
            raise ValueError(case)
        finally:
            tests.evaluate_packet = original
    print(json.dumps(dict(killed=killed)))


if __name__ == "__main__":
    run()
