"""Development-only in-memory mutations with a green control."""

from pathlib import Path
import json
from . import test_bounds as tests


def run():
    src = Path(__file__).with_name("policy.py").read_text()
    original = tests.resolve
    killed = []
    for text, test, case in [
        ("or keys & blocked", tests.test_hold, "target"),
        ('or x["v"] >= y["v"]', tests.test_hold, "higher"),
        ("or h in batch", tests.test_tamper, "duplicate"),
        ("tag != label", tests.test_tamper, "tag"),
        (
            'or dict(x, day=y["day"], known=y["known"], v=y["v"]) != y',
            lambda _: tests.test_episode(),
            "episode",
        ),
    ]:
        test(case)
        if src.count(text) != 1:
            raise ValueError(text)
        env = {}
        exec(src.replace(text, "" if text.startswith("or ") else "False"), env)
        tests.resolve = env["resolve"]
        try:
            test(case)
        except AssertionError:
            killed.append(case)
        else:
            raise ValueError(text)
        finally:
            tests.resolve = original
    print(json.dumps(dict(killed=killed)))


if __name__ == "__main__":
    run()
