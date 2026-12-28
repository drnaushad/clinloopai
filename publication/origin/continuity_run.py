"""Supplementary re-export challenge. Does not alter the frozen primary results."""

import json
from collections import Counter
from .policy import capture, digest
from .run import cases, packet, proofs
from .continuity import guarded_read
from .notices import render


def run():
    totals = {}
    for identity, c, full, seen, expected, n in cases():
        # Model repeat export only for the eight prespecified error families.
        if not expected[1] - expected[0]:
            continue
        rows = seen
        log, current = capture(c, rows, 3)
        p = packet(c, rows)
        for name, previous, role in [
            ("previously_observed", full, "independent_pre_export"),
            ("never_observed", rows, "independent_pre_export"),
            ("unknown_lineage", rows, "unknown"),
        ]:
            prior = capture(c, previous, 2)[1]
            state = dict(current=current, prior=prior, provenance=role)

            def custody(scope):
                return state if scope == digest(c) else None

            en, ko = [
                guarded_read(p, [render(r, l) for r in rows], l, log, custody=custody)
                for l in ("en", "ko")
            ]
            if en != ko:
                raise ValueError("paired disagreement")
            truth = expected[0]
            got = proofs(en)
            if (name == "never_observed" and got != expected[1]) or (
                name != "never_observed" and en["state"] != "hold"
            ):
                raise ValueError("continuity")
            totals.setdefault(name, Counter()).update(
                packets=1,
                held=int(en["state"] == "hold"),
                spurious_paths=len(got - truth),
                withheld_valid_paths=len(truth - got),
                valid_paths=len(truth),
            )
    return totals


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=1))
