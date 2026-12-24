"""Fictional event generators. No scoring or graph imports."""

import random, json, hashlib
from pathlib import Path

# Domain, fictional action vocabulary. These specify data linkage only.
DOMAINS = [
    ("breast", "core_biopsy"),
    ("pulmonology", "chest_ct"),
    ("cardiology", "echocardiogram"),
    ("neurology", "brain_mri"),
    ("gastroenterology", "colonoscopy"),
    ("nephrology", "renal_ultrasound"),
    ("dermatology", "skin_biopsy"),
    ("endocrinology", "thyroid_ultrasound"),
    ("urology", "cystoscopy"),
    ("ophthalmology", "retinal_exam"),
    ("hematology", "blood_count"),
    ("hepatology", "liver_mri"),
    ("infectious_disease", "culture"),
    ("obstetrics", "ultrasound"),
    ("pediatrics", "hearing_test"),
    ("orthopedics", "radiograph"),
    ("oncology", "restaging_ct"),
    ("rheumatology", "joint_ultrasound"),
    ("otolaryngology", "audiogram"),
    ("pathology", "slide_review"),
]
# Target B complete under the fictional profile, independent of target A.
EXPECT = dict(
    intact=True,
    no_review=False,
    wrong_patient=False,
    wrong_site=False,
    wrong_episode=False,
    wrong_action=False,
    other_target=False,
    unknown_target=False,
    pre_index=False,
    late=False,
    future_record=False,
    withdrawn=False,
    replaced=False,
    reconfirmed=True,
    duplicate=True,
    contradictory=False,
    missing_version=False,
    out_of_order=False,
    mislinked=False,
    shipping_only=False,
    alternative=True,
    withdraw_all=False,
    future_void=True,
    earlier_arrives_late=True,
    same_target_wrong_specimen=False,
)


def build(domain, family, variant):
    label, action = DOMAINS[domain]
    rng = random.Random(2512 + domain * 1000 + list(EXPECT).index(family) * 4 + variant)
    index = rng.randrange(20, 300)
    context = dict(
        site=domain % 8,
        patient=f"p{variant}",
        episode=f"e{domain}",
        action=action,
        start=index,
        cutoff=index + 30,
        targets=["A", "B"],
    )

    def path(target, suffix=""):
        rows = []
        for i, kind in enumerate(("performed", "reported", "reviewed")):
            rows.append(
                dict(
                    site=context["site"],
                    patient=context["patient"],
                    episode=context["episode"],
                    action=action,
                    target=target,
                    chain=target + suffix,
                    kind=kind,
                    key=target + suffix + str(i),
                    v=1,
                    day=index + 2 * i + 1,
                    known=index + 2 * i + 1,
                    valid=True,
                    parent=None if not i else [rows[-1]["key"], 1],
                )
            )
        return rows

    rows = path("A")
    b = path("B")
    p, r, w = b
    if variant == 1:
        rows.pop()  # only B can be supported
    if variant == 2:
        rows += path("A", "alt")
    if variant == 3:
        rows.append(dict(rows[0], v=2, valid=False, known=index + 9))
    if family == "no_review":
        b.pop()
    if family == "wrong_patient":
        r["patient"] = "other"
    if family == "wrong_site":
        r["site"] = 99
    if family == "wrong_episode":
        r["episode"] = "other"
    if family == "wrong_action":
        p["action"] = "other"
    if family == "other_target":
        p["target"] = "C"
    if family == "unknown_target":
        p["target"] = None
    if family == "pre_index":
        p["day"] = index - 1
    if family == "late":
        w.update(day=index + 31, known=index + 31)
    if family == "future_record":
        w["known"] = index + 31
    if family in ("withdrawn", "alternative", "withdraw_all", "future_void"):
        b.append(
            dict(
                r,
                v=2,
                valid=False,
                known=index + (32 if family == "future_void" else 8),
            )
        )
    if family in ("replaced", "reconfirmed"):
        b.append(dict(r, v=2, known=index + 6))
        if family == "reconfirmed":
            b.append(dict(w, v=2, parent=[r["key"], 2], day=index + 7, known=index + 7))
    if family == "duplicate":
        b.append(dict(r))
    if family == "contradictory":
        b.append(dict(r, valid=False))
    if family == "missing_version":
        b.append(dict(r, v=None))
    if family == "out_of_order":
        w.update(day=index + 2)
    if family == "mislinked":
        r.update(parent=["A0", 1])
    if family == "shipping_only":
        p.update(kind="shipped")
    if family in ("alternative", "withdraw_all"):
        alt = path("B", "alt")
        b += alt
        if family == "withdraw_all":
            b.append(dict(alt[-1], v=2, known=index + 9, valid=False))
    if family == "earlier_arrives_late":
        r.update(known=index + 9, valid=False)
        b.append(dict(r, v=2, valid=True, known=index + 3))
        w.update(parent=[r["key"], 2])
    if family == "same_target_wrong_specimen":
        r.update(chain="other")
    rows += b
    rng.shuffle(rows)
    gold = (["A"] if variant in (0, 2) else []) + (["B"] if EXPECT[family] else [])
    return dict(
        domain=label,
        family=family,
        variant=variant,
        context=context,
        events=rows,
        gold=gold,
    )


def stream():
    for i in range(len(DOMAINS)):
        for f in EXPECT:
            for v in range(4):
                yield build(i, f, v)


if __name__ == "__main__":
    for case in stream():
        print(json.dumps(case, sort_keys=True))
