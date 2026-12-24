"""Exploratory review-only independent verifier. Never generates an obligation."""

import re, json
from .lab import verify, key, reader, ROOT, risks, independent
from .evaluate import score

PATH = re.compile(
    r"검체\s+([a-z]|\d{1,4})\s*[:：]\s*(?:침윤성\s*|편평세포|선|유두상|기저세포)?암종[.]?",
    re.I,
)
LABEL = re.compile(r"(?:specimen|검체)\s+([a-z]|\d{1,4})\s*[:：]", re.I)


def extract(t):
    segments = list(reader._segments(t))
    if [x for _, x in segments] != t.splitlines():
        raise ValueError("span mapping")
    empty = verify(t, [])
    if not empty["available"]:
        raise ValueError("refused")
    pool = {key(x) for x in empty["review_spans"] if x.get("reason") != "generic_alert"}
    old = verify(t, pool)
    if not old["available"]:
        raise ValueError("refused")
    base = {key(x) for x in old["items"]}
    guarded = (set() if risks(t) else base) | independent(t)
    out = set(guarded)
    labels = [m[1].upper() for m in LABEL.finditer(t)]
    for i, (start, line) in enumerate(segments, 1):
        m = PATH.fullmatch(line.strip())
        if not m or labels.count(m[1].upper()) != 1 or t.count(line) != 1:
            continue
        if risks(t) or reader.v7._VETO.search(t):
            continue
        if reader._verified(t, "abnormal_pathology", start, line):
            out.add(("abnormal_pathology", i))
    return {"catalogue": base, "extended": guarded, "candidate": out}


def main():
    data = json.loads((ROOT / "secondary.json").read_text())
    ledger = []
    for d in data:
        gold = set(map(tuple, d["labels"]))
        for arm, p in extract(d["text"]).items():
            ledger.append(
                dict(
                    id=d["id"],
                    arm=arm,
                    tp=sorted(p & gold),
                    fp=sorted(p - gold),
                    fn=sorted(gold - p),
                )
            )
    m = {
        arm: score([r for r in ledger if r["arm"] == arm])
        for arm in ["catalogue", "extended", "candidate"]
    }
    print(m)
    (ROOT / "secondary_results.json").write_text(
        json.dumps(dict(metrics=m, ledger=ledger), indent=1)
    )


if __name__ == "__main__":
    main()
