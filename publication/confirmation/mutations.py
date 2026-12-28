"""Each in-memory mutant must fail a specific assertion after a green control."""

import json
from pathlib import Path
from . import test_confirmation as tests


def run():
    source = Path(__file__).with_name("policy.py").read_text()
    original = tests.confirm
    killed = []
    for label, old, new, check in [
        (
            "ignore_epoch",
            'or proof["epoch"] != epoch',
            "",
            lambda: tests.test_unconfirmed("stale"),
        ),
        (
            "skip_manifest",
            'or reconcile(c, [], manifest, digest(manifest))["state"] == "hold"',
            "",
            lambda: tests.test_unconfirmed("broken"),
        ),
        (
            "ignore_disagreement",
            "or registered.get(key) != need",
            "",
            tests.test_shared_blind_spot,
        ),
        (
            "allow_newer",
            "or v >= high",
            "",
            lambda: tests.test_no_resurrection("withdrawn"),
        ),
        (
            "skip_absent_records",
            "for h in sorted(missing):",
            "for h in []:",
            tests.test_all_history_required,
        ),
    ]:
        check()
        if source.count(old) != 1:
            raise ValueError(label)
        scope = {}
        exec(source.replace(old, new), scope)
        tests.confirm = scope["confirm"]
        try:
            check()
        except AssertionError:
            killed.append(label)
        else:
            raise ValueError(label)
        finally:
            tests.confirm = original
    print(json.dumps(dict(killed=killed)))


if __name__ == "__main__":
    run()
