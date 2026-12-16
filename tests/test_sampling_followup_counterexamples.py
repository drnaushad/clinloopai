"""Synthetic development pairs for sampling support with otherwise valid linkage."""

import pytest

from test_sampling_support_safety import assess


# Keep these literal labels independent of the classifier. Each adjacent pair
# contrasts completed sampling with a reason to leave coverage for review.
CASES: list[tuple[str, bool]] = [
    ('Breast biopsy performed. No complications after biopsy.', True),
    ('Breast biopsy attempted. No specimen obtained.', False),
    ('Breast biopsy completed. Pathology report not yet available.', True),
    ("Breast biopsy wasn't performed.", False),
    ('Breast biopsy performed. Follow-up visit scheduled next week.', True),
    ('Breast biopsy scheduled next week.', False),
    ('Breast biopsy completed. Pathology results are still unknown.', True),
    ('Breast biopsy completion is still unknown.', False),
    ('Breast biopsy performed. Patient declined analgesia.', True),
    ('Patient declined breast biopsy today.', False),
    ('Breast biopsy done. Specimens sent to pathology.', True),
    ('Breast biopsy attempted but no tissue was collected.', False),
    ('유방 생검 시행함. 출혈 없음.', True),
    ('유방 생검 시도했으나 검체 채취 실패.', False),
    ('유방 조직검사 완료. 병리 결과는 아직 미확인.', True),
    ('유방 조직검사 안 했습니다.', False),
    ('유방 생검 완료. 다음 주 외래 방문 예정.', True),
    ('다음 주 유방 생검 예정.', False),
    ('유방 생검 시행함. 악성 여부는 병리 결과 대기 중.', True),
    ('유방 생검 시행 여부 확인 불가.', False),
    ('유방 생검 완료. 환자는 진통제 투여 거부.', True),
    ('환자가 유방 생검을 거부했습니다.', False),
    ('유방 조직검사를 시행하고 검체를 병리과로 보냈습니다.', True),
    ('유방 조직검사를 하지 못했습니다.', False),
]


@pytest.mark.parametrize('text,expected_supported', CASES)
def test_sampling_and_followup_are_distinct(text: str, expected_supported: bool) -> None:
    result = assess(text=text)
    if expected_supported:
        assert result.status == 'supported'
        assert result.covered_mentions and not result.missing_mentions
    else:
        assert result.status in {'conflicting', 'unresolved', 'rejected'}
        assert result.missing_mentions and not result.covered_mentions


@pytest.mark.parametrize('text,quote', [
    ('Breast biopsy performed. Correction: no specimen was obtained.', 'Breast biopsy performed.'),
    ('유방 생검 완료. 정정: 검체 채취 실패.', '유방 생검 완료.'),
])
def test_sampling_failure_outside_evidence_span(text: str, quote: str) -> None:
    result = assess(text=text, quote=quote)
    assert result.status in {'conflicting', 'unresolved', 'rejected'}
    assert not result.covered_mentions
