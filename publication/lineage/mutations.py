"""Each deliberately removed check must break a development test."""

import json
from pathlib import Path
from . import test_lineage as tests


def run():
    src = Path(__file__).with_name("policy.py").read_text()
    original = tests.read
    killed = []
    for text, new, test, mode in [
        ("unresolved | forks", "unresolved", tests.test_hold, "fork"),
        ("or keys & blocked", "", tests.test_connected, "parent"),
        ('or x["v"] >= y["v"]', "", tests.test_hold, "later"),
        ('or dict(x, v=y["v"], day=y["day"]) != y', "", tests.test_hold, "changed"),
        ('z["known"] <= earliest', "True", tests.test_hold, "premature"),
        ("if earliest < start:", "if False:", tests.test_hold, "start"),
        ('or cert["binding"] != key', "", tests.test_tamper, "unbound"),
        ("or h in pairs", "", tests.test_tamper, "duplicate"),
        ("or h in approved", "", tests.test_date_record, "duplicate"),
    ]:
        test(mode)
        assert src.count(text) == 1
        env = {}
        exec(src.replace(text, new), env)
        tests.read = env["read"]
        try:
            test(mode)
        except AssertionError:
            killed.append([test.__name__, mode])
        else:
            raise ValueError(mode)
        finally:
            tests.read = original
    print(json.dumps(dict(killed=killed)))


if __name__ == "__main__":
    run()
