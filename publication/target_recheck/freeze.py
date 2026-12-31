"""Counterbalance target position and diagnosis within matched fictional cases."""

import json

FAMILIES = (
    "reversed",
    "middle",
    "edges",
    "single",
    "mixed",
    "changed",
    "episode",
    "sides",
)


def panel():
    rows = []
    for n in range(16):
        for lang in ("en", "ko"):
            en = lang == "en"
            heading, impression = (
                ("Findings:", "Impression)") if en else ("소견)", "판독：")
            )
            left = f"Left pneumothorax, {n+3} mm." if en else f"좌측 기흉 {n+3} mm."
            right = (
                f"Right apical pneumothorax, {n+6} mm."
                if en
                else f"우측 폐첨부 기흉 {n+6} mm."
            )
            facts = [
                left,
                "Acute left pulmonary embolism." if en else "좌측 급성 폐색전증.",
                (
                    f"Left parietal acute subdural hematoma, {n+5} mm."
                    if en
                    else f"좌측 두정엽 급성 경막하출혈 {n+5} mm."
                ),
                right,
            ]
            order = [0, 1, 2, 3] if n % 2 == 0 else [3, 1, 0, 2]
            kind = "Lesion" if en else "병변"

            def add(family, lines, groups, ids):
                rows.append(
                    dict(
                        id=f"{family}-{n}-{lang}",
                        family=family,
                        lang=lang,
                        text=("\r\n" if n % 3 else "\n").join(lines),
                        groups=groups,
                        ids=ids,
                        complete=groups is not None,
                    )
                )

            for j, indices in enumerate([[3, 2, 1, 0], [1, 2], [0, 3], [2], [2, 0, 3]]):
                labels = [
                    str(101 + n * 4 + i) if (j + n) % 2 else chr(65 + (n + 5 * i) % 26)
                    for i in range(4)
                ]
                body = [
                    f"{kind} {labels[i]}: {facts[order[(i+n+j)%4]]}" for i in range(4)
                ]
                summary = [("  " if j == 4 else "") + body[i] for i in indices]
                groups = [[i + 2] for i in range(4)]
                for k, idx in enumerate(indices):
                    groups[idx].append(7 + k)
                add(
                    FAMILIES[j],
                    [heading, *body, impression, *summary],
                    groups,
                    sorted(sum(groups, [])),
                )
            changed = (
                body[0].replace("mm.", "cm.")
                if "mm." in body[0]
                else body[0].replace("left", "right").replace("좌측", "우측")
            )
            add(
                "changed",
                [heading, *body, impression, changed, body[1]],
                None,
                [2, 3, 4, 5, 7, 8],
            )
            add(
                "episode",
                [
                    heading,
                    *body,
                    "New examination" if en else "새 검사",
                    impression,
                    body[2],
                    body[0],
                ],
                None,
                [2, 3, 4, 5, 8, 9],
            )
            add("sides", [right, left], [[1], [2]], [1, 2])
    return rows


if __name__ == "__main__":
    print(json.dumps(panel(), ensure_ascii=False, indent=2))
