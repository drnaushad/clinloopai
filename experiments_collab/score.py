"""Exact source mention endpoint, not a clinical completion score."""

import collections, json, statistics, random
from .specialists import ROOT, ROLE
from .collaborate import run, cohort


def evaluate():
    docs = cohort()
    traces = run()
    refs = json.loads((ROOT / "labels.json").read_text())
    assert set(refs) == set(docs)
    rows = list(map(json.loads, (ROOT / "outputs.jsonl").read_text().splitlines()))
    assert len(rows) == len(docs) * len(ROLE)
    labels = list(traces[0]["arms"]) + list(ROLE)
    ledger = []
    for x in traces:
        uid = x["id"]
        gold = set(map(tuple, refs[uid]))
        assert (
            x["human_review_required"]
            and not x["clinical_use_authorized"]
            and not x["authorizes_closure"]
        )
        assert (
            set(x["arms"]["graph_anchored"])
            <= set(x["arms"]["hybrid"])
            <= set(x["arms"]["deterministic"])
        )
        for label in labels:
            pred = set(x["arms"].get(label, x["models"].get(label, [])))
            ledger.append(
                dict(
                    id=uid,
                    arm=label,
                    tp=len(pred & gold),
                    fp=len(pred - gold),
                    fn=len(gold - pred),
                    extras=sorted(pred - gold),
                    misses=sorted(gold - pred),
                )
            )

    def stats(l):
        t, p, n = (sum(r[k] for r in l) for k in ["tp", "fp", "fn"])
        return dict(
            tp=t,
            fp=p,
            fn=n,
            precision=t / (t + p) if t + p else None,
            recall=t / (t + n) if t + n else None,
            f1=2 * t / (2 * t + p + n) if 2 * t + p + n else None,
        )

    result = {}
    for label in labels:
        records = [r for r in ledger if r["arm"] == label]
        out = result[label] = dict(
            all=stats(records),
            **{
                lang: stats([r for r in records if r["id"].startswith(lang)])
                for lang in ("en", "ko")
            }
        )
        if label in ROLE:
            raw = [r for r in rows if r["name"] == label]
            out.update(
                role=ROLE[label],
                available=sum(r["ok"] for r in raw),
                tokens=sum(r.get("tokens") or 0 for r in raw),
                median_seconds=statistics.median(r["seconds"] for r in raw),
            )
    rng = random.Random(6197)

    def boot(other):
        diffs = []
        for j in range(1, 17):
            pair = [r for r in ledger if int(r["id"][3:]) == j]

            def hits(k):
                return sum(r["tp"] for r in pair if r["arm"] == k)

            diffs.append(
                (
                    hits("hybrid") - hits(other),
                    sum(r["tp"] + r["fn"] for r in pair if r["arm"] == other),
                )
            )
        a = []
        for _ in range(2000):
            t, n = map(sum, zip(*rng.choices(diffs, k=16)))
            if n:
                a.append(t / n)
        a.sort()
        return [a[int(len(a) * i)] for i in [0.025, 0.975]]

    summary = dict(
        arms=result,
        recall_delta_95_descriptive={
            k: boot(k) for k in ["lead", "deterministic", "graph_anchored"]
        },
        requests=len(rows),
        available=sum(r["ok"] for r in rows),
        incomplete=sum(bool(r.get("incomplete")) for r in rows),
        tokens=sum(r.get("tokens") or 0 for r in rows),
        seconds=sum(r["seconds"] for r in rows),
        edges=sum(len(x["graph"]["edges"]) for x in traces),
        unlinked_edges=sum(
            "mention" not in e for x in traces for e in x["graph"]["edges"]
        ),
        review_only=sum(len(x["review_only"]) for x in traces),
    )
    for key, obj in [("metrics", summary), ("ledger", ledger), ("traces", traces)]:
        (ROOT / (key + ".json")).write_text(
            json.dumps(obj, indent=1, ensure_ascii=False) + "\n"
        )


if __name__ == "__main__":
    evaluate()
