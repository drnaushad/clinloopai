"""In-memory negative controls, one broken check at a time."""

import json
from pathlib import Path
from . import test_reissue as tests


def run():
    source = Path(__file__).with_name("policy.py").read_text()
    original = tests.verify
    killed = []
    for old, new, test, case in [
        (
            'or record["binding"] != ticket',
            "",
            tests.test_renewal_veto,
            "other_receipt",
        ),
        (
            'or record["role"] != "independent-reissue-v1"',
            "",
            tests.test_renewal_veto,
            "different_role",
        ),
        (
            "if proof != dict(",
            "if False and proof != dict(",
            tests.test_withdrawal_not_outvoted,
            "empty",
        ),
        (
            "or digest(dict(r, valid=True)) not in current",
            "",
            tests.test_even_disposition_cannot_override_version,
            "future_void",
        ),
        (
            'if digest(renewed["prior"]) != digest(old(scope)["current"]):',
            "if False:",
            tests.test_renewal_veto,
            "prior",
        ),
    ]:
        test(case)
        assert source.count(old) == 1
        space = {}
        exec(source.replace(old, new), space)
        tests.verify = space["verify"]
        try:
            test(case)
        except AssertionError:
            killed.append(case)
        else:
            raise ValueError(case)
        finally:
            tests.verify = original
    print(json.dumps(dict(killed=killed)))


if __name__ == "__main__":
    run()
