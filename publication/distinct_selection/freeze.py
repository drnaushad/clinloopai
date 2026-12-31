"""Generate the frozen English and Korean fictional selection panel."""

import json

POSITIVE = (
    "two_mirrored",
    "three_reordered",
    "four_partial",
    "four_indented",
    "one_repeated",
)
CONTROL = ("changed_measurement", "different_exam", "separate_sides")
LABELS = (
    ("M", "R", "T", "V"),
    ("11", "13", "17", "19"),
    ("H", "D", "W", "J"),
    ("23", "29", "37", "41"),
    ("A", "L", "N", "S"),
    ("43", "47", "53", "59"),
    ("Z", "X", "Y", "Q"),
    ("61", "67", "71", "73"),
)


def panel():
    rows = []
    for variant, labels in enumerate(LABELS):
        size = 10 + variant
        for lang in ("en", "ko"):
            en = lang == "en"
            heading, impression = (
                ("Findings)", "Conclusion:") if en else ("소견：", "결론)")
            )
            left = (
                f"Left apical pneumothorax, {size} mm."
                if en
                else f"좌측 폐첨부 기흉 {size} mm."
            )
            right = (
                f"Right pneumothorax, {size+2} mm." if en else f"우측 기흉 {size+2} mm."
            )
            facts = [
                left,
                "Acute right pulmonary embolism." if en else "우측 급성 폐색전증.",
                (
                    f"Right frontal acute subdural hematoma, {size+4} mm."
                    if en
                    else f"우측 전두부 급성 경막하출혈 {size+4} mm."
                ),
                right,
            ]
            kind = "Lesion" if en else "병변"
            labelled = [f"{kind} {label}: {fact}" for label, fact in zip(labels, facts)]
            specs = [
                ("two_mirrored", 2, [0, 1], False),
                ("three_reordered", 3, [2, 0, 1], False),
                ("four_partial", 4, [1, 3], False),
                ("four_indented", 4, [3, 1, 2, 0], True),
                ("one_repeated", 3, [1], False),
            ]

            def add(family, lines, ids, groups):
                rows.append(
                    dict(
                        id=f"{family}-{variant}-{lang}",
                        family=family,
                        lang=lang,
                        text=("\r\n" if variant % 2 else "\n").join(lines),
                        ids=ids,
                        groups=groups,
                        complete=groups is not None,
                    )
                )

            for family, n, order, indent in specs:
                summary = [labelled[i] for i in order]
                if indent:
                    summary = ["\t" + text + " " for text in summary]
                groups = [[i + 2] for i in range(n)]
                for index, item in enumerate(order):
                    groups[item].append(n + 3 + index)
                add(
                    family,
                    [heading, *labelled[:n], impression, *summary],
                    sorted(i for group in groups for i in group),
                    groups,
                )

            changed = labelled[0].replace(f"{size} mm.", f"{size+8} mm.")
            add(
                "changed_measurement",
                [heading, *labelled[:2], impression, changed, labelled[1]],
                [2, 3, 5, 6],
                None,
            )
            episode = "Separate examination" if en else "다른 검사"
            add(
                "different_exam",
                [heading, *labelled[:2], episode, impression, *labelled[:2]],
                [2, 3, 6, 7],
                None,
            )
            add("separate_sides", [left, right], [1, 2], [[1], [2]])
    return rows


if __name__ == "__main__":
    print(json.dumps(panel(), ensure_ascii=False, indent=2))
