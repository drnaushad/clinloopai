"""Hold observations fixed, independently evaluate genuine conflicting events."""

from pathlib import Path
from collections import Counter
import json
from .cases import cases
from publication.transfer.experiment import evaluate
from .recount import paths


def check():
    out = Counter()
    with Path(__file__).with_name("evidence").joinpath("fresh.jsonl").open() as f:
        for line, (identity, c, full, seen, *_) in zip(f, cases(), strict=True):
            rec = json.loads(line)
            assert rec["id"] == identity
            if identity[1] not in ("mixed_later", "mixed_collision", "mixed_retarget"):
                continue
            extra = [r for r in seen if r not in full]
            assert extra and all(not r["valid"] for r in extra)
            intact = evaluate(c, full)
            genuine = evaluate(c, full + extra)
            assert len(intact - genuine) == 1
            new = paths(rec["scoped"])
            assert new <= genuine
            out.update(
                pairs=1,
                unsafe_scoped=len(new - genuine),
                unsafe_if_ignored=len(intact - genuine),
                safe_gains=len(new - paths(rec["baseline"])),
                held_despite_valid=len(genuine - new),
            )
    assert out["pairs"] == 2016
    print(json.dumps(out, sort_keys=True))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    check()
