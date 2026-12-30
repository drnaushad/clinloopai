"""Author a paired fictional panel using layout and identity contrasts."""

import json

panel = []
for n, (a, b) in enumerate([("B", "C"), ("17", "19"), ("G", "K"), ("28", "31")]):
    thickness = n + 4
    for lang in ("en", "ko"):
        ko = lang == "ko"
        findings = "소견：" if ko else "Findings:"
        summary = "판독)" if ko else "Impression)"
        label = "병변" if ko else "Lesion"
        left = (
            f"좌측 급성 경막하출혈 {thickness} mm."
            if ko
            else f"Left acute subdural hematoma, {thickness} mm."
        )
        right = (
            f"우측 기흉 {thickness+1} mm."
            if ko
            else f"Right pneumothorax, {thickness+1} mm."
        )
        first, second = f"{label} {a}: {left}", f"{label} {b}: {right}"
        block = [findings, first, second, summary]
        after = "다른 검사" if ko else "Separate examination"
        occult = (
            "좌측 두정엽 급성 경막하출혈."
            if ko
            else "Left parietal acute subdural hematoma."
        )
        changed = first.replace(f"{thickness} mm.", f"{thickness+2} mm.")
        cases = {
            "mirrored": (block + [first, second], [[2, 5], [3, 6]], [2, 3, 5, 6], True),
            "reordered": (
                block + [second, first],
                [[2, 6], [3, 5]],
                [2, 3, 5, 6],
                True,
            ),
            "subset": (block + [second], [[2], [3, 5]], [2, 3, 5], True),
            "spacing": (
                block + ["  " + first + " ", "\t" + second],
                [[2, 5], [3, 6]],
                [2, 3, 5, 6],
                True,
            ),
            "measurement": (block + [changed, second], None, [2, 3, 5, 6], False),
            "unlabelled": ([findings, left, summary, occult], None, [2, 4], False),
            "episode": (
                [findings, first, second, after, summary, first, second],
                None,
                [2, 3, 6, 7],
                False,
            ),
            "distinct": ([left, right], [[1], [2]], [1, 2], True),
        }
        for family, (lines, groups, ids, complete) in cases.items():
            panel.append(
                dict(
                    id=f"{family}-{n}-{lang}",
                    family=family,
                    lang=lang,
                    text=("\r\n" if n % 2 else "\n").join(lines),
                    groups=groups,
                    ids=ids,
                    complete=complete,
                )
            )
print(json.dumps(panel, ensure_ascii=False, indent=2))
