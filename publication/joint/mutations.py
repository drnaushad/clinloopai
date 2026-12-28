"""Single safety mutations in memory against green development controls."""

from pathlib import Path
import json
from . import test_joint as tests


def run():
    src = Path(__file__).with_name("policy.py").read_text()
    original = tests.compare
    killed = []
    for text, new, test, mode in [
        ("unresolved | forks", "unresolved", lambda _: tests.test_fork(), "fork"),
        ("or keys & blocked", "", tests.test_dependency, "chain"),
        (
            'date_pair(dict(x, known=y["known"]), y, rows, start)',
            "True",
            tests.test_invalid,
            "parent",
        ),
        ("and time_pair(", "and (lambda *_: True)(", tests.test_invalid, "child"),
        (
            'if min(x["known"], y["known"]) < max(x["day"], y["day"]):',
            "if False:",
            tests.test_invalid,
            "cross",
        ),
        ("or h in approved", "", tests.test_joint_receipt, "duplicate"),
        (
            "or h in reviewed",
            "",
            lambda _: tests.test_repeat_unresolved(),
            "repeat_unresolved",
        ),
        ('tag != "correct_both_times"', "False", tests.test_joint_receipt, "tag"),
    ]:
        test(mode)
        if src.count(text) != 1:
            raise ValueError(text)
        env = {}
        exec(src.replace(text, new), env)
        tests.compare = env["compare"]
        try:
            test(mode)
        except AssertionError:
            killed.append([test.__name__, mode])
        else:
            raise ValueError(text)
        finally:
            tests.compare = original
    print(json.dumps(dict(killed=killed)))


if __name__ == "__main__":
    run()
