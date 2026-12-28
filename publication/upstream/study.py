"""Practice only. No participant identifiers, enrollment or real reports."""

import json
from pathlib import Path
from .policy import review, seal, digest
from publication.transfer.experiment import case

# Different families per reader. A language counterpart never goes to that reader.
families = ("lost_void", "intact", "same_count_substitution", "lost_fact")
labels = {
    "en": (
        "Fictional exercise",
        "Revision log",
        "Inventory differs at",
        "No discrepancy recorded",
        "Reconcile before relying on",
        "Select all supported sequences or mark insufficient. Record the exact versions and any uncertainty.",
        "performed",
        "reported",
        "reviewed",
        "Day",
        "Version",
        "No disputed sequence indicated",
    ),
    "ko": (
        "가상 사례 연습",
        "기록 이력",
        "기록 목록 불일치",
        "기록된 불일치 없음",
        "근거로 사용하기 전에 확인 필요",
        "근거가 있는 기록의 연결을 모두 선택하거나 근거 불충분으로 표시하세요. 정확한 버전과 불확실한 점을 기록하세요.",
        "시술 시행",
        "결과 보고",
        "결과 검토",
        "일차",
        "버전",
        "확인이 필요한 연결 없음",
    ),
}


def cards():
    for lang, words in labels.items():
        for order in range(2):
            for j, family in enumerate(families):
                c, full, seen = case(family, 1, 1, 0)
                first = seal(c, seen, "export", 2)
                other = seal(c, full, "journal", 2)
                state = review(
                    c,
                    seen,
                    first,
                    other,
                    epoch=2,
                    pins={"export": digest(first), "journal": digest(other)},
                )
                if state["state"] == "hold":
                    raise ValueError("unavailable study packet")
                aid = (order + j) % 2
                code = f"{lang}-{order+1}-{j+1}"
                lines = [words[0], words[1]]
                for x in sorted(seen, key=lambda r: (r["day"], r["key"])):
                    lines.append(
                        f'{words[9]} {x["day"]} · {x["key"]} · {words[10]} {x["v"]} · '
                        + words[6 + int(x["key"][-1])]
                    )
                lines.append(
                    (words[2] + " " + ", ".join(state["excluded"]))
                    if state["excluded"]
                    else words[3]
                )
                if aid:
                    lines.append(
                        (words[4] + " A0 → A1 → A2") if state["excluded"] else words[11]
                    )
                lines.extend(
                    [
                        words[5],
                        "□ A0 → A1 → A2",
                        "□ C0 → C1 → C2",
                        "□ " + ("Insufficient" if lang == "en" else "근거 불충분"),
                    ]
                )
                yield dict(
                    code=code,
                    arm=aid,
                    family=family,
                    language=lang,
                    text="\n\n".join(lines),
                )


def score(schedule, answers, reference):
    """Return counts only. Never infer safety from unanswered or unlabelled cases."""
    ids = [x["code"] for x in schedule]
    if (
        not ids
        or len(ids) != len(set(ids))
        or set(answers) - set(ids)
        or set(reference) != set(ids)
    ):
        raise ValueError("unmatched or duplicate assignments")
    totals = {}
    for row in schedule:
        k = row["code"]
        ref = reference[k]
        if not ref or ref.get("adjudicated") is not True:
            raise ValueError("unresolved reference")
        valid, invalid = set(ref["valid"]), set(ref["invalid"])
        if valid & invalid or valid | invalid != {"A", "C"}:
            raise ValueError("incomplete path labels")
        count = totals.setdefault(
            (row["language"], row["arm"]),
            dict(assigned=0, missing=0, unsafe=0, valid=0, retained=0, uncertain=0),
        )
        count["assigned"] += 1
        count["valid"] += len(valid)
        if k not in answers:
            count["missing"] += 1
            continue
        chosen = answers[k]
        if (
            type(chosen) is not list
            or not chosen
            or len(chosen) != len(set(chosen))
            or (chosen != ["?"] and not set(chosen) <= valid | invalid)
        ):
            raise ValueError("invalid answer")
        count["unsafe"] += int(bool(set(chosen) & invalid))
        count["retained"] += len(set(chosen) & valid)
        count["uncertain"] += int(chosen == ["?"])
    return totals


if __name__ == "__main__":
    for row in cards():
        print("## " + row["code"] + "\n\n" + row["text"] + "\n")
