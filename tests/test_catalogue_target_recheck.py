import json
import pytest
from src.clinloop_engine.catalogue_instances import read_distinct_instances

TEXT = """Findings:
Lesion A: right pneumothorax.
Lesion B: left pneumothorax.
Lesion C: acute pulmonary embolism.
Lesion D: acute subdural hematoma.
Impression:
Lesion B: left pneumothorax.
Lesion D: acute subdural hematoma."""


def response(ids):
    return {
        "model": "fixture",
        "done": True,
        "done_reason": "stop",
        "text": json.dumps(
            {"items": [{"category": "critical_finding", "span_id": i} for i in ids]}
        ),
    }


def run(first, second, text=TEXT):
    prompts = []

    def call(prompt, system):
        prompts.append(prompt)
        if len(prompts) == 1:
            return response(first)
        if second is None:
            raise TimeoutError()
        return second

    result = read_distinct_instances(text, call, recheck=True)
    return result, prompts


def test_partial_recheck_preserves_every_original_and_requires_review():
    r, p = run([7, 4], response([2]))
    assert len(p) == 2
    source, choices = p[1].split("\nCandidates:\n")
    assert all(f"[{i}] {line}" in source for i, line in enumerate(TEXT.splitlines(), 1))
    assert [x.split()[2] for x in choices.splitlines()] == ["2", "5"]
    assert [x["span_id"] for x in r["items"]] == [2, 4, 7]
    assert r["verification_incomplete"] and r["recheck"]["accepted"] == [2]
    assert {s["span_id"] for s in r["review_spans"]} == {5, 8}


def test_complete_requires_fresh_support():
    r, p = run([3, 4], response([2, 5]))
    assert len(p) == 2 and not r["verification_incomplete"]
    assert (
        len(r["items"]) == 4
        and not r["authorizes_closure"]
        and r["human_review_required"]
    )
    assert all(not i["identity_verified"] for i in r["items"])


@pytest.mark.parametrize(
    "second",
    [
        None,
        response([]),
        response([2, 3]),
        response([2, 2]),
        response([2, 8]),
        response([True]),
        dict(response([2]), done=False),
        dict(response([2]), model="other"),
        dict(response([2]), text='{"items":[],"items":[]}'),
    ],
)
def test_bad_or_empty_second_answer_cannot_replace_first(second):
    r, p = run([3, 4], second)
    assert len(p) == 2 and r["verification_incomplete"]
    assert [x["span_id"] for x in r["items"]] == [3, 4]
    assert not r["recheck"]["accepted"]


@pytest.mark.parametrize(
    "ids,text",
    [
        ([], TEXT),
        ([2, 2], TEXT),
        ([2, 3, 4, 5], TEXT),
        ([2], TEXT + "\nCorrection: wrong report."),
        ([2], TEXT.replace("Impression:", "New examination\nImpression:")),
        (
            [2],
            TEXT.replace("Impression:\nLesion B: left", "Impression:\nLesion B: right"),
        ),
    ],
)
def test_no_extra_inference_on_abstention_conflict_or_completion(ids, text):
    _, p = run(ids, response([5]), text)
    assert len(p) == 1
