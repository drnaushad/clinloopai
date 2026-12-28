"""One changed condition per development counterexample."""

from pathlib import Path
import json
from . import test_front as tests


def run():
    source = Path(__file__).with_name("policy.py").read_text()
    original = tests.compare
    killed = []
    for text, new, test, case in [
        ("or keys & blocked", "", tests.test_hold, "same"),
        ("label != tag", "False", tests.test_pins, "tag"),
        ("or h in group", "", tests.test_pins, "duplicate"),
        ("or pairs[h] != t", "", tests.test_pins, "mismatch"),
        ("h in both and joint_pair", "joint_pair", tests.test_pins, "absent"),
        ("joint_pair(x, y, rows, start)", "True", tests.test_hold, "previous"),
    ]:
        test(case)
        if source.count(text) != 1:
            raise ValueError(text)
        env = {}
        exec(source.replace(text, new), env)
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
