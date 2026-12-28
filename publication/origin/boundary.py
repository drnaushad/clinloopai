"""Additional check of the actual guarded entry point with a prior log prefix."""

from collections import Counter
import json
from .cases import cases
from .notices import render
from .policy import capture, digest
from .continuity import guarded_read
from .run import packet, proofs


def run():
    result = Counter()
    for identity, c, full, seen, expected, n in cases():
        data = packet(c, seen)
        # This synthetic prefix precedes the final captured record.
        log, current = capture(c, full, 3)
        prior = capture(c, full[:-1], 2)[1]

        def custody(scope):
            if scope != digest(c):
                raise ValueError("scope")
            return dict(
                current=current, prior=prior, provenance="independent_pre_export"
            )

        for lang in ("en", "ko"):
            notes = [render(r, lang) for r in seen]
            decision = guarded_read(data, notes, lang, log, custody=custody)
            if (
                decision["state"] == "hold"
                or proofs(decision) != expected[2]
                or len(decision["excluded"]) != n
            ):
                raise ValueError(identity)
            if guarded_read(data, notes, lang, log)["state"] != "hold":
                raise ValueError("no custodian")
            result[lang] += 1
    return result


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
