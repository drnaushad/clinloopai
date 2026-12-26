"""Three-arm counterbalancing rehearsal only. No participant data or assignments."""

from itertools import permutations
from collections import Counter
import json

ARMS = ("unaided", "model", "evidence_view")


def schedule():
    slots = []
    for lang in ("en", "ko"):
        for i, order in enumerate(permutations(ARMS)):
            for period, arm in enumerate(order):
                for case in range(4):
                    slots.append(
                        dict(
                            language=lang,
                            slot=i,
                            period=period,
                            arm=arm,
                            scenario=period * 4 + case,
                        )
                    )
    return slots


def validate(rows):
    expected = Counter(
        (lang, i, k) for lang in ("en", "ko") for i in range(6) for k in range(12)
    )
    if Counter((x["language"], x["slot"], x["scenario"]) for x in rows) != expected:
        raise ValueError("case repeated or omitted")
    period = Counter((r["language"], r["period"], r["arm"]) for r in rows)
    balance = Counter((r["language"], r["scenario"], r["arm"]) for r in rows)
    if (
        len(period) != 18
        or set(period.values()) != {8}
        or len(balance) != 72
        or set(balance.values()) != {2}
    ):
        raise ValueError("imbalance")
    for lang in ("en", "ko"):
        sequences = []
        for slot in range(6):
            sequence = []
            for p in range(3):
                a = {
                    r["arm"]
                    for r in rows
                    if r["slot"] == slot and r["language"] == lang and r["period"] == p
                }
                if len(a) != 1:
                    raise ValueError("period crossover")
                sequence.append(a.pop())
            sequences.append(tuple(sequence))
        if set(sequences) != set(permutations(ARMS)):
            raise ValueError("sequence imbalance")
    return dict(
        slots=12, decisions=len(rows), enrolled=0, approved=False, synthetic_only=True
    )


if __name__ == "__main__":
    rows = schedule()
    print(json.dumps(dict(summary=validate(rows), design=rows), indent=1))
