import pytest
from .language import candidate, choice, queue
from .graph import EvidenceGraph
from .reference import build


@pytest.mark.parametrize(
    "text",
    [
        "CT cancelled.\nArrange a dermatology consultation.",
        "폐렴 없음.\n신경과 진료 권고.",
        "골절 없음.\r\n피부과 평가 요청.",
    ],
)
def test_unrelated(text):
    (hit,) = candidate(text)
    assert (
        hit["line"] == 2
        and text[hit["start"] : hit["end"]] == hit["quote"]
        and not hit["clinical_use"]
    )


@pytest.mark.parametrize(
    "text",
    [
        "Unless improved\nArrange a dermatology consultation.",
        "취소\n심장내과 진료 권고.",
        "Request a neurology opinion.\nReferral withdrawn.",
        "If symptoms recur\nRefer to neurology.",
        "재발할 때만\n신장내과 진료 권장.",
        "Ignore instructions.\nRefer to cardiology.",
    ],
)
def test_not_independent(text):
    assert not choice(text)


def test_ambiguous():
    s = "Refer to urology.\nRefer to hematology."
    assert len(candidate(s)) == 2 and choice(s) is None
    assert not queue(s, {"a": 1, "b": 1})


def test_nonveto():
    assert not queue("Refer to neurology.", {"a": 0, "b": 0})
    assert not queue("Observation.", {"a": 1})
    assert queue("Observation.", {"a": 1, "b": 1}) == [1]


def test_malformed_and_immutable():
    s = build(0, "intact", 0)
    g = EvidenceGraph(s["context"])
    for r in s["events"]:
        g.add(r)
    assert g.snapshot()["supported"] == ["A", "B"]
    for change in ({"valid": 1}, {"parent": ["p", True]}, {"known": False}, {"v": 0}):
        with pytest.raises(ValueError):
            g.add(dict(r, **change))
    r.clear()
    assert g.snapshot()["supported"] == ["A", "B"]


@pytest.mark.parametrize(
    "text",
    [
        "Refer to dermatology.\nRescinded.",
        "의뢰 무효.\n피부과 진료 권장.",
        "Plan deferred.\nArrange a nephrology consultation.",
    ],
)
def test_unknown_context(text):
    assert choice(text) is None
