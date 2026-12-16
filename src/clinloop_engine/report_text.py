"""
report_text.py — Small, transparent helpers for reading free-text clinical reports

Negation is read within one sentence:
  * before the finding: "no", "negative for", "without", "no evidence of", …
    A negation carries across a list joined by "or"/"nor" ("no haemorrhage,
    mass effect, or acute infarct") but stops at a comma that starts a new
    statement ("no consolidation, large right pneumothorax").
  * after the finding: "is not identified", "is no longer seen", "has
    resolved", "excluded", "없음", "보이지 않음", …

"No (interval) change / growth in the 7 mm nodule" is not a negation of the nodule.
"""

import re
from typing import Optional

NEGATION_TRIGGER = re.compile(
    # Longest first: "no evidence of" must not be read as "no" (the distance check counts from the trigger)
    r"\b(no evidence of|negative for|free of|clear of|absence of|without|no|not)\b",
    re.IGNORECASE,
)
# A size, side or severity makes the last item of a comma list its own statement:
# "no consolidation, large right pneumothorax" reports a pneumothorax
_QUALIFIED = re.compile(r"\b(?:large|small|moderate|tiny|trace|right|left|bilateral|apical|basal|tension|new|"
                        r"increas\w*|persistent)\b|\d", re.IGNORECASE)
# Negation after the finding: "pneumothorax has resolved", "carcinoma is not identified", "결절 없음"
NEGATION_AFTER = re.compile(
    r"^[^.;]{0,25}?(\b(?:is|are|was|were)\s+(?:not|no\s+longer)\s+(?:seen|identified|present|demonstrated|"
    r"visualized|evident|appreciated)\b|\bno\s+longer\b|\b(?:has|have)\s+resolved\b|\b(?:excluded|ruled out)\b"
    r"|^\s*[:=-]\s*(?:not\s+(?:identified|seen|present|detected|found)|absent|negative|none)\b)"
    # Korean negation closes its own clause: "낭성 병변, 주췌관 확장이나 고형 성분 없음" negates the solid part only
    # "변화 없음", "크기 증가 없음" (no change, no growth) speak about change, not absence
    r"|^[^.;,]{0,25}?(?<!변화 )(?<!변화)(?<!변화가 )(?<!증가 )(?<!증가)(?<!차이 )(?:없|음성|아님|배제|않|안\s*(?:함|됨|보임))",
    re.IGNORECASE,
)
# "No change", "no significant interval change": a statement about change, not absence
_NO_CHANGE = re.compile(r"\bno\s+(?:significant\s+|appreciable\s+|interval\s+)*(?:change|growth|increase|enlargement)\b"
                        r"(?:\s+(?:in|of|since))?", re.IGNORECASE)
_SENTENCE_START = re.compile(r"(?:\.\s|;|\n)")


def not_negated(text: str, start: int) -> bool:
    """True unless a negation earlier in the same sentence applies to the text at ``start``."""
    begin = max((m.end() for m in _SENTENCE_START.finditer(text, 0, start)), default=0)
    window = _NO_CHANGE.sub(lambda m: " " * len(m.group(0)), text[begin:start])
    triggers = list(NEGATION_TRIGGER.finditer(window))
    if not triggers:
        return True
    gap = window[triggers[-1].end():]
    if "," not in gap:
        return len(gap) > 60          # too far away to apply
    last_item = gap.rsplit(",", 1)[1]
    in_list = re.search(r"\b(?:or|nor)\b", last_item) or re.match(r"\s*and\b", last_item)
    if not in_list:
        # A middle item of a negated list: "without septation, mural nodule, calcification or enhancing
        # component" (short items, and the list goes on to "or"/"nor" before the clause ends)
        rest = re.split(r"[.;\n]", text[start:start + 120], maxsplit=1)[0]
        items = gap.split(",")[1:]
        head = re.split(r",|\b(?:or|nor)\b", rest)[0]
        # A measured finding ("9 mm nodule") is reported as present, whatever list it sits in
        in_list = all(len(i.split()) <= 4 for i in items) and re.search(r"\b(?:or|nor)\b", rest) \
            and not re.search(r"\b(?:is|are|was|were|with|measur\w*|seen|noted)\b|\d\s*(?:mm|cm)\b", head, re.I) \
            and not re.search(r"\d\s*(?:mm|cm)\b", items[-1] if items else "", re.I)
    if not in_list:
        # The bare last item of a comma list with no "or": "negative for consolidation, pleural effusion,
        # pneumothorax." At least three items, and nothing after the finding in its sentence
        sentence_rest = re.split(r"[.;\n]", text[start:start + 120], maxsplit=1)[0]
        items = gap.split(",")
        in_list = gap.rstrip().endswith(",") and len(items) >= 3 \
            and all(len(i.split()) <= 4 for i in items[1:-1]) \
            and "," not in sentence_rest and len(sentence_rest.split()) <= 3 \
            and not _QUALIFIED.search(sentence_rest)
    return not in_list


# A list of bare nouns shares its negation: "늑골 골절이나 기흉, 혈흉 없음" (no pneumothorax, no haemothorax)
_KO_LIST_NEGATED = re.compile(r"^\s*(?:,\s*[가-힣A-Za-z]{1,8}\s*)+(?:등\s*)?(?:은|는|이|가)?\s*(?:없|음성|아님)")
# …but a measured finding is present: "8 mm 결절, 흉수 없음" is a nodule and no effusion
_MEASURED = re.compile(r"\d\s*(?:mm|cm|밀리|센티)", re.I)


def affirmed(text: str, match: re.Match) -> bool:
    if not not_negated(text, match.start()) or NEGATION_AFTER.search(text[match.end():]):
        return False
    return not (_KO_LIST_NEGATED.match(text[match.end():])
                and not _MEASURED.search(re.split(r"[.;,\n]", text[max(0, match.start() - 30):match.start()])[-1]
                                         + match.group(0)))


def first_affirmed(pattern: re.Pattern, text: str) -> Optional[re.Match]:
    """First affirmed match ("negative for X; Y present" finds Y; "X is not identified" is skipped)."""
    for m in pattern.finditer(text):
        if affirmed(text, m):
            return m
    return None


def span(text: str, match: re.Match, pad: int = 40) -> str:
    return text[max(0, match.start() - pad): match.end() + pad].strip()


def sentence(text: str, start: int, end: int) -> str:
    """The sentence around a match ('1.4 cm' is not a sentence break)."""
    left = max(text.rfind(". ", 0, start), text.rfind(";", 0, start), text.rfind("\n", 0, start))
    rights = [i for i in (text.find(". ", end), text.find(";", end), text.find("\n", end)) if i != -1]
    return text[left + 1: min(rights) if rights else len(text)]


def previous_sentence(text: str, start: int) -> str:
    left = max(text.rfind(". ", 0, start), text.rfind(";", 0, start), text.rfind("\n", 0, start))
    if left <= 0:
        return ""
    return sentence(text, max(0, left - 1), max(0, left - 1))


class NormalizedView:
    """Search-only NFKC view with reversible original codepoint intervals.

    Evidence and identifiers must use original text, never normalized spelling.
    Combining marks and Hangul V/T jamo stay attached to their source cluster.
    """
    def __init__(self, original: str):
        import unicodedata
        self.original = original
        clusters = []
        for i, char in enumerate(original):
            attached = unicodedata.category(char).startswith('M') or '\u1160' <= char <= '\u11ff'
            if attached and clusters:
                clusters[-1][1] = i + 1
            else:
                clusters.append([i, i + 1])
        chars, starts, ends = [], [], []
        for a, b in clusters:
            value = unicodedata.normalize('NFKC', original[a:b])
            value = value.translate(str.maketrans({'‐':'-', '‑':'-', '–':'-', '—':'-'}))
            chars.append(value); starts.extend([a] * len(value)); ends.extend([b] * len(value))
        self.text = ''.join(chars)
        self.starts, self.ends = starts, ends

    def interval(self, start: int, end: int):
        if not 0 <= start < end <= len(self.text):
            raise ValueError('Clinical text interval requires review')
        return self.starts[start], self.ends[end - 1]
