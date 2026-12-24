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


def test_containment_and_identity():
    from .scope import scoped

    for t in [
        "출혈 발생 시:\n혈액내과 진료 권고.",
        "검체 A: 암종 음성.\n검체 A: 암종.",
        "No pneumothorax.\nRight pneumothorax.",
        "No pneumonia.\nPossible left pneumothorax.",
    ]:
        assert not scoped(t)
    assert scoped("검체 W: 악성 음성.\n검체 X: 침윤성 암종.") == {
        ("abnormal_pathology", 2)
    }
