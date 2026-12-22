import json
import pytest
from src.clinloop_engine.catalogue_instances import read_instances

C = "critical_finding"


def run(text, ids, cat=C):
    calls = []

    def model(prompt, system):
        calls.append(prompt)
        return {
            "model": "test",
            "text": json.dumps({"items": [dict(category=cat, span_id=i) for i in ids]}),
        }

    r = read_instances(text, model)
    assert (
        len(calls) == 1
        and r["human_review_required"]
        and not r["clinical_use_authorized"]
    )
    for it in r["items"] + r["review_spans"]:
        assert text[it["source_start"] : it["source_end"]] == it["quote"]
    return r


@pytest.mark.parametrize(
    "text,cat",
    [
        ("Left pneumothorax.\nRight pneumothorax.", C),
        ("좌측 급성 경막하출혈.\r\n우측 급성 경막하출혈.", C),
        ("急\nAcute pulmonary embolism.\nLarge pneumothorax.", C),
        (
            "Lesion A: repeat MRI in 2 months.\nLesion D: repeat CT in 8 months.",
            "imaging_followup",
        ),
        ("검체 A: 선암.\n검체 B: 침윤성 선암.", "abnormal_pathology"),
        ("Left pneumothorax.; Right pneumothorax.", C),
    ],
)
def test_independent_sources(text, cat):
    ids = [3, 2] if text.startswith("急") else [2, 1]
    r = run(text, ids, cat)
    assert [i["span_id"] for i in r["items"]] == sorted(ids)
    assert (
        len({i["mention_id"] for i in r["items"]}) == 2
        and not r["verification_incomplete"]
    )
    assert r["items"] == run(text, ids[::-1], cat)["items"]
    assert run(text, ids[:1], cat)["verification_incomplete"]


@pytest.mark.parametrize(
    "text",
    [
        "Left apical pneumothorax.\nSmall pneumothorax.",
        "Lesion A: left pneumothorax.\nLesion A: right pneumothorax.",
        "Left and right pneumothorax.\nLeft pneumothorax.",
        "Left pneumothorax.\nLeft apical pneumothorax.",
        "Findings: Lesion A: left pneumothorax, 3 mm.\nImpression: Lesion A: left pneumothorax, 6 mm.",
    ],
)
def test_unresolved(text):
    r = run(text, [1, 2])
    assert r["verification_incomplete"] and len(r["items"]) <= 1 and r["review_spans"]


def test_repeat_is_explicit_and_preserved():
    t = "Findings: Lesion B: right pneumothorax.\nConclusion: Lesion B: right pneumothorax."
    r = run(t, [2, 1])
    assert len(r["items"]) == 1 and len(r["items"][0]["supporting_spans"]) == 1
    assert (
        not r["verification_incomplete"]
        and r["dropped"] == 0
        and r["corroborating"] == 1
    )
    assert run(t, [1, 1])["verification_incomplete"]


def test_denials_and_injections():
    for t in [
        "Acute pulmonary embolism\nnot identified.",
        "Acute pneumothorax.\nCorrection: artifact only.",
        "No evidence of left pneumothorax; right pneumothorax.",
        "과거력: 좌측 기흉; 우측 기흉.",
    ]:
        r = run(t, [1])
        assert not r["items"] and r["verification_incomplete"]


def test_context_cannot_disappear():
    r = run("Acute pulmonary embolism.\nCorrection: wrong study.", [])
    assert r["verification_incomplete"] and r["screened"]
    r = run("Acute pulmonary embolism\nnot identified.", [])
    assert not r["items"] and r["screened"] and not r["verification_incomplete"]
    r = run(
        "Findings: Lesion B: right pneumothorax.\nLater study\nConclusion: Lesion B: right pneumothorax.",
        [1, 3],
    )
    assert r["verification_incomplete"] and not r["corroborating"]
