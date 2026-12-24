from .lab import *
from collections import Counter, defaultdict
from math import ceil, log, sqrt
import random, statistics, hashlib


def read(name):
    return json.loads((ROOT / name).read_text())


def checked():
    for line in (ROOT / "freeze.sha256").read_text().splitlines():
        h, n = line.split()
        if hashlib.sha256((ROOT / n).read_bytes()).hexdigest() != h:
            raise ValueError("source changed")


def score(rows):
    tp = sum(len(i["tp"]) for i in rows)
    fp = sum(len(i["fp"]) for i in rows)
    fn = sum(len(i["fn"]) for i in rows)
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        precision=tp / (tp + fp) if tp + fp else None,
        recall=tp / (tp + fn) if tp + fn else None,
        f1=2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None,
    )


def intervals(data, k):
    rng = random.Random(31415)
    paired = []
    for j in range(1, 25):
        pair = [r for r in data if int(r["id"][2:]) == j]
        h = score([r for r in pair if r["arm"] == "hybrid"])
        c = score([r for r in pair if r["arm"] == k])
        paired.append((h["tp"] - c["tp"], h["tp"] + h["fn"]))
    a = []
    for _ in range(5000):
        num, den = map(sum, zip(*rng.choices(paired, k=24)))
        if den:
            a.append(num / den)
    a.sort()
    return [a[int(len(a) * p)] for p in [0.025, 0.975]]


def power():
    # illustrative planning only, paired normal approximation, independent units
    return {
        str(p): dict(
            independent_pairs=ceil(
                (1.96 * sqrt(p) + 1.2816 * sqrt(p - 0.05**2)) ** 2 / 0.05**2
            )
        )
        for p in (0.1, 0.2, 0.3)
    }


def run():
    checked()
    docs = read("docs.json")
    groups = {digest(d): {} for d in docs}
    outputs = list(map(json.loads, (ROOT / "responses.jsonl").read_text().splitlines()))
    for r in outputs:
        g = groups[r["doc"]]
        if r["arm"] in g or r["arm"] not in ("lead", "second", "rag"):
            raise ValueError("duplicate")
        g[r["arm"]] = r
    traces = [assess(d, groups[digest(d)]) for d in docs]
    refs = read("reference.json")
    assert len(docs) == len(groups) == len(refs) == 48
    ledger = []
    for d, t in zip(docs, traces):
        assert all(
            d["text"][x["start"] : x["end"]] == x["quote"] for x in t["evidence"]
        )
        gold = set(map(tuple, refs[d["id"]]))
        for arm, pairs in t["arms"].items():
            p = set(map(tuple, pairs))
            ledger.append(
                dict(
                    id=d["id"],
                    lang=d["lang"],
                    arm=arm,
                    tp=sorted(p & gold),
                    fp=sorted(p - gold),
                    fn=sorted(gold - p),
                )
            )
    results = {}
    for a in traces[0]["arms"]:
        rows = [r for r in ledger if r["arm"] == a]
        results[a] = {
            "all": score(rows),
            **{l: score([r for r in rows if r["lang"] == l]) for l in ["ko", "en"]},
        }
    old = read("../experiments_collab/cases.json")
    development = [assess(d, {}) for d in old]
    neg = read("../experiments_collab/labels.json")

    def info(ts, labels):
        return {
            key: sum(
                len(r["raw"]["edges"] if k == "raw" else r[k])
                for r in ts
                if not onlyneg or not labels[r["id"]]
            )
            for key, k, onlyneg in [
                ("all", "raw", False),
                ("active", "active", False),
                ("negative_raw", "raw", True),
                ("negative_active", "active", True),
                ("review_edges", "quarantine", False),
            ]
        }

    summary = dict(
        results=results,
        paired_hybrid_recall_delta={
            k: intervals(ledger, k)
            for k in ("catalogue", "extended", "guarded", "lead", "rag")
        },
        historical=info(development, neg),
        fresh=info(traces, refs),
        counterfactual=counterfactual(),
        review=sum(t["review"] for t in traces),
        failures=dict(Counter(k for t in traces for k in t["failed"])),
        attempts=len(outputs),
        tokens=sum(r.get("tokens") or 0 for r in outputs),
        seconds=sum(r["seconds"] for r in outputs),
        power=power(),
        zero_harm_n=ceil(log(0.05) / log(0.995)),
    )
    for name, item in [
        ("results", summary),
        ("cases_scored", traces),
        ("errors", ledger),
        ("development", development),
    ]:
        (ROOT / (name + ".json")).write_text(
            json.dumps(item, ensure_ascii=False, indent=1) + "\n"
        )


if __name__ == "__main__":
    run()
