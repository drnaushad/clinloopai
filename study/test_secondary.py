from .secondary import extract


def test_pathology():
    assert extract("검체 B: 침윤성 암종.")["candidate"] == {("abnormal_pathology", 1)}
    for t in [
        "검체 B: 암종 의심.",
        "검체 C: 암종.\n철회.",
        "검체 D: 암종.\n검체 D: 암종.",
        "검체 B: 암종 없음.",
    ]:
        assert not extract(t)["candidate"]
