"""Deterministic synthetic reference generator. Independent of scoring code."""

from datetime import date, timedelta
from random import Random

SPECIALTIES = (
    ("cardiology", "심장내과"),
    ("neurology", "신경과"),
    ("oncology", "종양내과"),
    ("urology", "비뇨의학과"),
    ("nephrology", "신장내과"),
    ("gastroenterology", "소화기내과"),
    ("ophthalmology", "안과"),
    ("hematology", "혈액내과"),
    ("pulmonology", "호흡기내과"),
    ("dermatology", "피부과"),
    ("endocrinology", "내분비내과"),
    ("orthopedic", "정형외과"),
    ("hepatology", "간담도내과"),
    ("rheumatology", "류마티스내과"),
    ("otolaryngology", "이비인후과"),
    ("infectious diseases", "감염내과"),
)
FORMS = (
    ("Arrange a {} consultation.", "{} 협진 권장.", 2),
    ("Please refer to {}.", "{} 진료 권고합니다.", 2),
    ("A {} opinion is requested.", "{} 의견을 요청합니다.", 2),
    ("Request assessment by {}.", "{} 평가 의뢰 바랍니다.", 2),
    ("Previous {} review only.", "이전 {} 진료 기록.", 0),
    ("Refer to {} only if bleeding recurs.", "출혈이 재발할 때만 {} 의뢰 권장.", 0),
    ("{} consultation advised.\nReferral withdrawn.", "{} 협진 권고.\n의뢰 철회.", 0),
    ("No {} consultation recommended.", "{} 협진 불필요.", 0),
)


def reports():
    rng = Random(2512)
    for i in range(10000):
        f = i % 8
        specialty = (i // 8) % 16
        when = date(2024, 1, 1) + timedelta(days=rng.randrange(700))
        a, b, line = FORMS[f]
        for j, (lang, form) in enumerate([("en", a), ("ko", b)]):
            header = ("Visit" if not j else "방문") + f" {when} / S{i:05}"
            yield i, lang, f, specialty, header + "\n" + form.format(
                SPECIALTIES[specialty][j]
            ), line


# Bitmask of supported targets at cutoff, explicitly specified per family.
TRUTH = {
    "both": 3,
    "only_a": 1,
    "only_b": 2,
    "wrong_target": 1,
    "wrong_episode": 1,
    "generic": 0,
    "correction": 3,
    "late": 1,
    "duplicate": 1,
    "retracted": 1,
}


def histories(n=100000):
    rng = Random(2512)
    for i in range(n):
        # Same local patient numbers recur at different sites.
        site, p = i % 8, i // 8
        family = list(TRUTH)[(p + site) % 10]
        day = rng.randrange(1000, 1800)
        due = day + rng.randint(14, 60)
        # logical event, version, recorded day, occurrence day, episode, type, target
        events = [
            ("index", 1, day, day, 1, "recommend", "AB"),
            ("order", 1, day + 1, day + 1, 1, "order", "AB"),
            ("book", 1, day + 2, day + 2, 1, "schedule", "AB"),
            ("old", 1, day - 1, day - 1, 1, "sample", "B"),
            ("a", 1, day + 3, day + 3, 1, "sample", "A"),
            ("b", 1, day + 4, day + 4, 1, "sample", "B"),
            ("ship", 1, day + 5, day + 5, 1, "shipping", "B"),
            ("call", 1, day + 6, day + 6, 1, "contact", "B"),
            ("note", 1, day + 7, day + 7, 1, "note", "AB"),
            ("plan", 1, day + 8, day + 8, 1, "plan", "AB"),
        ]
        if family == "only_a":
            events[5] = ("b", 1, day + 4, day + 4, 1, "cancel", "B")
        if family == "only_b":
            events[4] = ("a", 1, day + 3, day + 3, 1, "cancel", "A")
        if family == "wrong_target":
            events[5] = (*events[5][:-1], "C")
        if family == "wrong_episode":
            events[5] = (*events[5][:4], 2, "sample", "B")
        if family == "generic":
            for k in (4, 5):
                events[k] = (*events[k][:-1], "?")
        if family == "correction":
            events[5] = (*events[5][:-1], "C")
            events[8] = ("b", 2, day + 7, day + 4, 1, "sample", "B")
        if family == "late":
            events[5] = ("b", 1, due + 1, due + 1, 1, "sample", "B")
        if family == "duplicate":
            events[5] = (*events[5][:-1], "A")
        if family == "retracted":
            events[8] = ("b", 2, day + 7, day + 4, 1, "void", "B")
        rng.shuffle(events)
        yield (i, site, p, day, due), family, [(site, p, *x) for x in events]
