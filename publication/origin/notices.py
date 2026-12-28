"""Exact fictional notice grammar. Unsupported or ambiguous text cannot clear a hold."""

from publication.nature.graph import validate
from .policy import assess

ACTIONS = {
    "sample": ("Breast core biopsy", "유방 중심부바늘생검"),
    "ct": ("Chest CT", "흉부 전산화단층촬영"),
    "echo": ("Echocardiography", "심장초음파검사"),
    "scope": ("Colonoscopy", "대장내시경검사"),
}
LANG = {
    "en": (
        "Site Patient Episode Action Target Chain Event Version Parent Day Available Stage Status".split(),
        ["Performed", "Reported", "Reviewed"],
        ["Withdrawn", "Recorded"],
        "Unknown",
        "None",
    ),
    "ko": (
        "기관 환자 진료회차 검사 대상 경로 사건 버전 상위사건 시행일 확인가능일 단계 상태".split(),
        ["시행", "결과보고", "검토"],
        ["철회", "기록"],
        "불명",
        "없음",
    ),
}
STAGES = ("performed", "reported", "reviewed")


def render(r, lang):
    keys, stages, status, unknown, empty = LANG[lang]
    fields = [
        r["site"],
        r["patient"],
        r["episode"],
        ACTIONS[r["action"]][int(lang == "ko")],
        r["target"],
        r["chain"],
        r["key"],
        unknown if r["v"] is None else r["v"],
        "@".join(map(str, r["parent"])) if r["parent"] else empty,
        r["day"],
        r["known"],
        stages[STAGES.index(r["kind"])],
        status[int(r["valid"])],
    ]
    return " | ".join(f"{k}={v}" for k, v in zip(keys, fields, strict=True))


def parse(c, text, lang):
    if type(text) is not str or len(text) > 2048 or not text.isprintable():
        raise ValueError("notice")
    keys, stages, status, unknown, empty = LANG[lang]
    parts = text.split(" | ")
    values = []
    for k, p in zip(keys, parts, strict=True):
        name, v = p.split("=")
        if k != name or not v or v.strip() != v:
            raise ValueError("field")
        values.append(v)
    (
        site,
        patient,
        episode,
        action,
        target,
        chain,
        key,
        version,
        parent,
        day,
        known,
        stage,
        valid,
    ) = values
    if any(
        not all(x.isalnum() or x in "-_" for x in value)
        for value in (patient, episode, target, chain, key)
    ):
        raise ValueError("identifier")
    if parent != empty:
        who, rev = parent.split("@")
        if not who or not all(x.isalnum() or x in "-_" for x in who):
            raise ValueError("parent")
        parent = [who, int(rev)]
    else:
        parent = None
    lookup = {v[int(lang == "ko")]: k for k, v in ACTIONS.items()}
    r = dict(
        site=int(site),
        patient=patient,
        episode=episode,
        action=lookup[action],
        target=target,
        chain=chain,
        key=key,
        v=None if version == unknown else int(version),
        parent=parent,
        day=int(day),
        known=int(known),
        kind=STAGES[stages.index(stage)],
        valid=bool(status.index(valid)),
    )
    if not validate(c, r) or render(r, lang) != text:
        raise ValueError("scope or format")
    return r


def read(packet, notes, lang, log, pin):
    try:
        if type(notes) is not list or not notes or len(notes) > 256:
            raise ValueError("size")
        decoded = [parse(packet["c"], n, lang) for n in notes]
        if decoded != packet["rows"]:
            raise ValueError("evidence differs")
        return assess(dict(packet, rows=decoded), log, trusted_checkpoint=pin)
    except (ValueError, KeyError, TypeError, OverflowError):
        return dict(
            state="hold", flagged=True, excluded=[], paths=[], clinical_use=False
        )
