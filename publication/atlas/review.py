"""Post hoc suggestion only. Never generate an obligation."""

import json, re
from collections import Counter
from study.lab import risks, EN, KO
from study.scope import CONDITION
from .score import rules, count, rates, ROOT

DEPENDENT = re.compile(
    r"\b(?:only after|in case|subject to|following recurrence)\b|(?:을|할|될|길|는|인|한|질|을수|날)?\s*때(?:에)?(?:만|는|도)?(?:\s|[,.:]|$)|(?:으|라|다|되|하|없|있|지|하였|되었|나|오|보이|생기|악화되|재발하)면(?:\s|[,.:]|$)|경우|한해|조건부|수 있",
    re.I,
)
REQUEST = re.compile(
    rf"(?:(?:please )?(?:request|obtain|seek|arrange) (?:an? )?{EN} (?:opinion|consult|consultation|assessment|review)|(?:an? )?{EN} (?:opinion|consult|consultation|assessment|review) (?:is )?requested|{KO}\s*(?:전문의\s*)?(?:평가|소견|자문|협진|진료)(?:을|를)?\s*요청(?:함|합니다)?)\.?",
    re.I,
)


def suggestion(text):
    if not text or len(text.encode()) > 6000:
        return None
    if DEPENDENT.search(text) or CONDITION.search(text):
        return 0
    value = rules(text)
    if value != 0 or risks(text):
        return value
    # Require a single full request without surrounding unparsed context.
    if len(text.splitlines()) == 1 and REQUEST.fullmatch(text.strip()):
        return 1
    return 0


def check():
    rows = []
    data = json.loads((ROOT / "challenge.json").read_text())
    counters = {arm: Counter() for arm in ("original", "proposal")}
    for i, (a, b, g) in enumerate(data):
        for lang, text in (("en", a), ("ko", b)):
            row = dict(
                pair=i,
                lang=lang,
                gold=g,
                original=rules(text),
                proposal=suggestion(text),
            )
            for arm, c in counters.items():
                count(c, row[arm], g)
            rows.append(row)
    return dict(rows=rows, metrics={k: rates(c) for k, c in counters.items()})


if __name__ == "__main__":
    print(json.dumps(check(), indent=1))
