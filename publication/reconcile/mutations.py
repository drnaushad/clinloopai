"""In-memory removal of individual controls, with a green control first."""

import json
from pathlib import Path
from . import test_reconcile as tests


def run():
    src = Path(__file__).with_name("policy.py").read_text()
    original = tests.assess
    killed = []
    for snippet, patch, test, name in [
        ("unresolved | forks", "unresolved", tests.test_invalid, "fork"),
        ('max(x["known"], y["known"])', 'y["known"]', tests.test_invalid, "late"),
        ('or x["v"] >= y["v"]', "", tests.test_invalid, "higher"),
        (
            'or dict(x, v=y["v"], known=y["known"]) != y',
            "",
            tests.test_invalid,
            "changed",
        ),
        ("or keys & blocked", "", tests.test_bridge, "chain"),
        ('or doc["binding"] != ticket', "", tests.test_bad_audit, "binding"),
        ('or doc["role"] != role', "", tests.test_bad_audit, "role"),
        ('or doc["binding"] != key', "", tests.test_integrity, "receipt"),
    ]:
        test(name)
        if src.count(snippet) < 1:
            raise ValueError(snippet)
        env = {}
        exec(src.replace(snippet, patch, 1), env)
        tests.assess = env["assess"]
        try:
            test(name)
        except AssertionError:
            killed.append(name)
        else:
            raise ValueError(name)
        finally:
            tests.assess = original
    print(json.dumps(dict(killed=killed)))


if __name__ == "__main__":
    run()
