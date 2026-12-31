import json

import pytest

from src.clinloop_engine.catalogue_instances import (
    read_distinct_instances,
    read_section_instances,
)


def run(reader, text, ids, compact=False):
    prompts = []

    def model(prompt, _system):
        prompts.append(prompt)
        return {
            "text": json.dumps(
                {"items": [{"category": "critical_finding", "span_id": i} for i in ids]}
            )
        }

    model.compact_catalogue = compact
    result = reader(text, model)
    (prompt,) = prompts
    return prompt, result


@pytest.mark.parametrize("ko", [False, True])
@pytest.mark.parametrize("compact", [False, True])
def test_one_choice_per_proven_repeat_and_full_source_preserved(ko, compact):
    lines = (
        ["소견：", "병변 23: 좌측 기흉.", "병변 27: 급성 폐색전증.", "결론)"]
        if ko
        else [
            "Findings)",
            "Lesion 23: Left pneumothorax.",
            "Lesion 27: Acute pulmonary embolism.",
            "Impression:",
        ]
    )
    lines += [lines[2], lines[1]]
    text = "\r\n".join(lines)
    prompt, r = run(read_distinct_instances, text, [2, 3], compact)
    source, choices = prompt.split("\nCandidates:\n")
    assert all(f"[{i}] {line}" in source for i, line in enumerate(lines, 1))
    assert [line.split()[2] for line in choices.splitlines()] == ["2", "3"]
    assert not r["verification_incomplete"] and len(r["items"]) == 2
    assert [it["supporting_spans"][0]["span_id"] for it in r["items"]] == [6, 5]
    assert not r["clinical_use_authorized"] and not r["authorizes_closure"]
    for it in r["items"]:
        for span in [it, *it["supporting_spans"]]:
            assert text[span["source_start"] : span["source_end"]] == span["quote"]
            assert span["human_review_required"] and not span["identity_verified"]


@pytest.mark.parametrize("ids", [[], [5], [2, 5], [2, 5, 5]])
def test_missing_distinct_finding_never_auto_selected(ids):
    text = "Findings:\nLesion A: left pneumothorax.\nLesion B: acute pulmonary embolism.\nConclusion:\nLesion A: left pneumothorax."
    _, r = run(read_distinct_instances, text, ids)
    assert r["verification_incomplete"]
    assert len(r["items"]) == bool(ids)
    assert 3 in [span["span_id"] for span in r["review_spans"]]
    if ids == [5]:
        assert (
            r["items"][0]["span_id"] == 5
            and r["items"][0]["supporting_spans"][0]["span_id"] == 2
        )


@pytest.mark.parametrize(
    "tail",
    [
        "Lesion A: left pneumothorax, 18 mm.",
        "Lesion A: left pneumothorax.\nCorrection: no pneumothorax.",
        "Separate exam\nLesion A: left pneumothorax.",
        "Left pneumothorax.",
    ],
)
def test_unproven_group_does_not_change_candidates_or_result(tail):
    text = f"Findings:\nLesion A: left pneumothorax.\nLesion B: acute pulmonary embolism.\nImpression:\n{tail}"
    old_prompt, old = run(read_section_instances, text, [2, 3, 5])
    new_prompt, new = run(read_distinct_instances, text, [2, 3, 5])
    assert old_prompt == new_prompt
    assert new["selection_version"] == "catalogue-source-pairs-v1"
    new.pop("selection_version")
    assert new == old
