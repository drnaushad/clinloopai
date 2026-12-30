import pytest
from tests.test_catalogue_instances import run


@pytest.mark.parametrize(
    "title,summary,line",
    [
        ("Findings:", "Impression:", "Lesion B: right pneumothorax."),
        ("소견)", "판독)", "병변 3: 좌측 급성 경막하출혈."),
    ],
)
@pytest.mark.parametrize("ids", [[2], [4], [4, 2]])
def test_explicit_adjacent_headers(title, summary, line, ids):
    text = "\r\n".join([title, line, summary, line])
    r = run(text, ids)
    assert not r["verification_incomplete"] and len(r["items"]) == 1
    (item,) = r["items"]
    (support,) = item["supporting_spans"]
    assert {item["span_id"], support["span_id"]} == {2, 4}
    for span in [item, support]:
        assert text[span["source_start"] : span["source_end"]] == line
        assert not span["identity_verified"]
    assert not r["authorizes_closure"]


@pytest.mark.parametrize("middle", ["", "Later study\n", "Correction: wrong side.\n"])
def test_unlabelled_duplicates_never_vanish(middle):
    text = (
        "Findings:\nLeft pneumothorax.\n" + middle + "Conclusion:\nLeft pneumothorax."
    )
    r = run(text, [])
    assert r["verification_incomplete"] and not r["items"]
    assert len(r["review_spans"]) == 2


def test_missing_and_rejected_both_explain_uncertainty():
    for ids in [[1], [2], [1, 2]]:
        r = run("Left apical pneumothorax.\nLeft pneumothorax.", ids)
        (s,) = r["review_spans"]
        assert r["review_context"][0]["review_reason"] == "unresolved_identity"
        assert r["review_context"][0]["compare_span_ids"] == [r["items"][0]["span_id"]]
        assert s["proposed"] == (len(ids) == 2)
        assert r["verification_incomplete"] and not s["identity_verified"]


def test_distinct_omission_not_identity():
    r = run("Left pneumothorax.\nRight pneumothorax.", [1])
    assert r["review_context"][0]["review_reason"] == "not_selected"


def test_label_is_not_enough_across_intervening_text():
    line = "Lesion B: right pneumothorax."
    for divider in ["Other visit", "정정", "New admission", "No longer present."]:
        r = run(f"Findings:\n{line}\n{divider}\nConclusion:\n{line}", [])
        assert r["verification_incomplete"] and not r["items"]


@pytest.mark.parametrize(
    "suffix", ["Correction: wrong study.", "정정: 오류.", "not identified."]
)
def test_correction_blocks_both_new_anchors(suffix):
    line = "Lesion C: left pneumothorax."
    r = run(f"Findings:\n{line}\nConclusion:\n{line}\n{suffix}", [2, 4])
    assert not r["items"] and r["verification_incomplete"]


def test_oversize_never_silent():
    text = "Left pneumothorax. " + "X" * 300
    r = run(text, [])
    assert r["verification_incomplete"] and r["review_spans"][0]["quote"] == text


def test_limit_and_omission_in_same_report():
    text = "X" * 301 + "\nLeft pneumothorax."
    r = run(text, [])
    assert r["verification_incomplete"]
    assert {s["review_reason"] for s in r["review_context"]} == {
        "line_limit",
        "not_selected",
    }
    assert "unclassified" not in r["unselected_categories"]
