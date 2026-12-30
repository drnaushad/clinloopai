import json

import pytest

from src.clinloop_engine.catalogue_instances import read_section_instances


def select(text, ids):
    def model(*_):
        return {
            "text": json.dumps(
                {"items": [{"category": "critical_finding", "span_id": i} for i in ids]}
            )
        }

    return read_section_instances(text, model)


@pytest.mark.parametrize(
    "before,heading,first,second",
    [
        (
            "Findings:",
            "Impression:",
            "Lesion Z: left apical pneumothorax.",
            "Lesion Y: acute pulmonary embolism.",
        ),
        ("소견：", "결론)", "병변 51: 좌측 기흉.", "병변 62: 급성 폐색전증."),
    ],
)
def test_reordered_sections_preserve_both_instances(before, heading, first, second):
    text = "\r\n".join([before, first, second, heading, " " + second, first])
    r = select(text, [2, 5])
    assert not r["verification_incomplete"]
    assert {
        frozenset([item["span_id"], *[s["span_id"] for s in item["supporting_spans"]]])
        for item in r["items"]
    } == {frozenset([2, 6]), frozenset([3, 5])}
    for it in r["items"]:
        for span in [it, *it["supporting_spans"]]:
            assert span["quote"] == text[span["source_start"] : span["source_end"]]
            assert not span["identity_verified"] and span["human_review_required"]
    assert not r["authorizes_closure"] and not r["clinical_use_authorized"]


@pytest.mark.parametrize(
    "second",
    [
        "Lesion W: right pneumothorax.",
        "Lesion V: left pneumothorax, 9 mm.",
        "Lesion V: no left pneumothorax.",
        "Lesion V: left pneumothorax.\nCorrection: No lesion.",
        "Lesion V: left pneumothorax.\n검체 R: 선암.",
        "Separate study\nLesion V: left pneumothorax.",
        "Lesion V: left pneumothorax.\nLesion V: left pneumothorax.",
    ],
)
def test_conflict_or_unresolved_scope_never_links(second):
    first = "Lesion V: left pneumothorax."
    other = "Lesion Q: acute pulmonary embolism."
    text = f"Findings:\n{first}\n{other}\nConclusion:\n{second}\n{other}"
    r = select(text, [2, 3, 5])
    assert r["verification_incomplete"]
    assert not any(it["supporting_spans"] for it in r["items"])


def test_repeated_unselected_target_is_never_promoted():
    first = "Lesion X: right pneumothorax."
    second = "Lesion H: acute pulmonary embolism."
    text = f"Findings:\n{first}\n{second}\nImpression:\n{first}\n{second}"
    r = select(text, [2])
    assert r["verification_incomplete"]
    assert len(r["items"]) == 1 and r["items"][0]["supporting_spans"][0]["span_id"] == 5
    assert sorted(s["span_id"] for s in r["review_spans"]) == [3, 6]
