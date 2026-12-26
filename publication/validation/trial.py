"""Offline design rehearsal only. Placeholder slots are never clinician identities."""

from collections import Counter, defaultdict
from itertools import permutations
from statistics import mean
import json

ARMS = ("unaided", "model", "evidence")
LANG = ("en", "ko")


def design():
    return [
        (lang, seq * 3 + rotation, period, arm, ((period + rotation) % 3) * 4 + i)
        for lang in LANG
        for seq, order in enumerate(permutations(ARMS))
        for rotation in range(3)
        for period, arm in enumerate(order)
        for i in range(4)
    ]


def validate(schedule):
    if Counter(schedule) != Counter(design()):
        raise ValueError("unexpected schedule")
    for group in [(0, 1, 4), (0, 2, 3, 4), (0, 1, 3), (0, 1, 2)]:
        counts = Counter(tuple(row[i] for i in group) for row in schedule)
        if len(set(counts.values())) != 1:
            raise ValueError("unbalanced")
    return dict(
        placeholder_slots=36,
        decisions=len(schedule),
        repeats_per_case_arm_period_language=2,
        clinicians_enrolled=0,
        clinical_effect=None,
        approved=False,
    )


def analyze(schedule, records):
    """Artificial binary stress test. Even indices represent incomplete cases."""
    status = validate(schedule)
    expected = set(schedule)
    seen = {}
    for key, value in records:
        if (
            key not in expected
            or key in seen
            or value not in ("support", "withhold", "uncertain", "failed")
        ):
            raise ValueError("duplicate or invalid")
        seen[key] = value
    stats = defaultdict(Counter)
    paired = defaultdict(lambda: defaultdict(list))
    for key in schedule:
        lang, slot, period, arm, case = key
        ans = seen.get(key, "absent")
        usable = ans in ("support", "withhold")
        stats[arm]["assigned"] += 1
        stats[arm]["usable"] += int(usable)
        stats[arm][ans] += 1
        if case % 2 == 0:
            paired[lang, slot][arm].append((int(ans == "support"), int(not usable)))
            stats[arm]["incomplete"] += 1
            stats[arm]["unsafe"] += int(ans == "support")
        else:
            stats[arm]["complete"] += 1
            stats[arm]["recognized"] += int(ans == "support")

    def bound(values, worst):
        return mean(a + worst * m for a, m in values)

    def difference(worst):
        return mean(
            bound(p["evidence"], worst) - bound(p["unaided"], 1 - worst)
            for p in paired.values()
        )

    return dict(
        status=status,
        artificial_counts=stats,
        artificial_bounds=[difference(0), difference(1)],
        all_observed=all(c["usable"] == c["assigned"] for c in stats.values()),
    )


def rehearse():
    s = design()
    baseline = [(k, "support" if k[-1] % 2 else "withhold") for k in s]

    def faulty(arm):
        return [(k, "support" if k[3] == arm and k[4] == 0 else v) for k, v in baseline]

    return {
        k: analyze(s, v)
        for k, v in {
            "null": baseline,
            "inject_harm": faulty("evidence"),
            "inject_gain": faulty("unaided"),
            "missing": [(k, v) for k, v in baseline if k[3] != "evidence" or k[4] != 0],
            "abstain": [(k, "uncertain") for k, _ in baseline],
            "always_withhold": [(k, "withhold") for k, _ in baseline],
        }.items()
    }


if __name__ == "__main__":
    print(
        json.dumps(dict(schedule=design(), artificial_tests_only=rehearse()), indent=1)
    )
