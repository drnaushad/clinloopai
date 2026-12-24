"""Post-hoc research candidate, independent of live service."""

from .secondary import *

CONDITION = re.compile(
    r"\b(?:when|provided|assuming|contingent|pending|upon|should symptoms)\b|(?:발생|유지|증가|진행|호전|변화|필요|악화|지속|재발|확인|출현|의심)\s*시(?:\s|[:：,.]|$)|(?:시|때)\s*[:：]|경우|면\s*[:：]",
    re.I,
)


def scoped(t):
    baseline = extract(t)
    if CONDITION.search(t):
        return set()
    if risks(t) != ["negative"] or len(t.splitlines()) != 2:
        return baseline["candidate"]
    a, b = t.splitlines()
    if not re.search(r"[.]$", a) or risks(b) or reader.v7._VETO.search(b):
        return set()
    # Only separate an explicit negative for a different named entity.
    if re.fullmatch(
        r"(?:no (?:pneumonia|pleural effusion)|(?:폐렴|흉수) 없음)\.", a, re.I
    ):
        if re.search(r"pneumothorax|기흉", b, re.I) and not re.search(
            r"pneumonia|effusion|흉수|폐렴", b, re.I
        ):
            return baseline["catalogue"] & {("critical_finding", 2)}
    x = LABEL.match(a)
    y = LABEL.match(b)
    if not x or not y or x[1].upper() == y[1].upper() or len(LABEL.findall(t)) != 2:
        return set()
    if not re.fullmatch(
        r"(?:negative for (?:malignancy|carcinoma)|(?:악성|암종) 음성)\.",
        a[x.end() :].strip(),
        re.I,
    ):
        return set()
    p = "abnormal_pathology"
    if (p, 2) in baseline["catalogue"] or (
        PATH.fullmatch(b) and reader._verified(t, p, t.index(b), b)
    ):
        return {(p, 2)}
    return set()


def check(data):
    ledger = []
    for d in data:
        out = scoped(d["text"])
        gold = set(map(tuple, d["labels"]))
        ledger.append(
            dict(
                id=d["id"],
                tp=sorted(out & gold),
                fp=sorted(out - gold),
                fn=sorted(gold - out),
            )
        )
    return dict(metrics=score(ledger), ledger=ledger)


if __name__ == "__main__":
    pairs = json.loads((ROOT / "holdout.json").read_text())
    cases = [
        dict(id=str(j) + lang, text=t, labels=g)
        for j, (a, b, g) in enumerate(pairs)
        for lang, t in [("en", a), ("ko", b)]
    ]
    out = dict(
        development=check(json.loads((ROOT / "secondary.json").read_text())),
        fresh=check(cases),
    )
    (ROOT / "scope_results.json").write_text(json.dumps(out, indent=1))
    print([v["metrics"] for v in out.values()])
