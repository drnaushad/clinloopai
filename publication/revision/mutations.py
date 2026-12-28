"""Each removed guard must change an independent case."""

from pathlib import Path
import json
from . import test_revision as tests


def run():
    src = Path(__file__).with_name("policy.py").read_text()
    original = tests.reconcile
    killed = []
    for text, test, name in [
        ('or x["v"] >= y["v"]', tests.test_refuse_even_with_receipt, "forward"),
        ('or dict(x, v=y["v"]) != y', tests.test_refuse_even_with_receipt, "changed"),
        ("or dict(x, valid=True) != y", tests.test_refuse_even_with_receipt, "later"),
        ('or proof["binding"] != anchor', tests.test_resolution, "stale"),
        ('or authority["binding"] != ticket', tests.test_retry, "foreign"),
        ('digest(custody["prior"]) != digest(last)', tests.test_retry, "prior"),
        (
            'or proof["role"] != "independent-resolution-v1"',
            tests.test_resolution,
            "foreign",
        ),
    ]:
        test(name)
        if src.count(text) != 1:
            raise ValueError(text)
        env = {}
        exec(src.replace(text, "" if text.startswith("or") else "False"), env)
        tests.reconcile = env["reconcile"]
        try:
            test(name)
        except AssertionError:
            killed.append([test.__name__, name])
        else:
            raise ValueError(text)
        finally:
            tests.reconcile = original
    print(json.dumps(dict(killed=killed)))


if __name__ == "__main__":
    run()
