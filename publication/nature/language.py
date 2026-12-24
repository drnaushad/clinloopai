"""Experimental referral review. Strictly separate from structured support."""

import re, hashlib
from study.lab import risks, EXPLICIT
from study.scope import CONDITION
from publication.atlas.review import DEPENDENT, REQUEST
from publication.atlas.cohort import SPECIALTIES


def alternatives(seq):
    return "(?:" + "|".join(re.escape(x) for x in seq) + ")"


en, ko = map(alternatives, zip(*SPECIALTIES))
CONSULT = re.compile(
    rf"(?:(?:please )?(?:request|arrange|seek|obtain) (?:an? )?{en} (?:consultation|review|opinion|assessment)|(?:an? )?{en} (?:assessment|opinion|consultation) (?:is )?requested|{ko}\s*(?:전문의\s*)?(?:상담|진료|협진|평가|소견|자문)(?:을|를)?\s*(?:요청|권고|권장)(?:함|합니다)?)\.?",
    re.I,
)
DISJOINT = re.compile(
    r"(?:(?:the )?(?:biopsy|MRI|CT) (?:was )?cancel(?:l)?ed|(?:생검|조직검사|MRI|CT)(?:은|는)? 취소(?:됨)?|(?:no (?:evidence of )?(?:pneumonia|infection|fracture|effusion))|(?:골절|감염|폐렴|흉수)(?: 증거)? 없음)\.",
    re.I,
)
VETO = re.compile(
    r"\b(?:could|would|after|unless|consider\w*|history|historical|past|withdrawn|formerly|optional|conditional)\b|과거|이전|당시|철회|고려|필요시|가능|취소|거절|보류|아직|만약|경우|[?？]",
    re.I,
)


def candidate(text):
    if not text or len(text.encode()) > 6000:
        return None
    lines = text.splitlines(keepends=True)
    if len(lines) > 32:
        return None
    offsets = []
    pos = 0
    for line in lines:
        body = line.rstrip("\r\n")
        if (
            not body.strip()
            or body != body.strip()
            or any(ord(x) < 32 or x in "\u2028\u2029\u200b" for x in body)
        ):
            return None
        offsets.append((pos, body))
        pos += len(line)
    hits = []
    unparsed = False
    for i, (start, line) in enumerate(offsets, 1):
        if DISJOINT.fullmatch(line):
            continue
        if (
            risks(line)
            or CONDITION.search(line)
            or DEPENDENT.search(line)
            or VETO.search(line)
        ):
            return []
        if any(rx.fullmatch(line) for rx in (EXPLICIT, REQUEST, CONSULT)):
            hits.append(
                dict(
                    line=i,
                    start=start,
                    end=start + len(line),
                    quote=line,
                    source=hashlib.sha256(text.encode()).hexdigest(),
                    clinical_use=False,
                )
            )
        elif not re.fullmatch(
            r"(?:findings|impression|plan|assessment|recommendations?|소견|결론|계획|권고)[:：]?",
            line,
            re.I,
        ):
            unparsed = True
    return None if unparsed and hits else hits


def choice(text):
    hits = candidate(text)
    if hits is None or len(hits) > 1:
        return None
    return hits[0]["line"] if hits else 0


def queue(text, votes):
    # Never replace a positive suggestion or turn votes into verified evidence.
    primary = choice(text)
    if primary != 0:
        return []
    return [
        n
        for n in range(1, len(text.splitlines()) + 1)
        if sum(type(x) is int and x == n for x in votes.values()) >= 2
    ]
