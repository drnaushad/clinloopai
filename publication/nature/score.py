"""Line selection and workload over fixed translation pairs. Never clinical use."""

import json, random, statistics
from collections import Counter, defaultdict
from .infer import ROOT, PINS, DOCS, CASES, digest, payload
from .language import choice, queue
from publication.atlas.review import suggestion
from publication.atlas.score import rules, count, rates, parse


def metrics(pred):
    by = defaultdict(Counter)
    for key, (_, gold) in DOCS.items():
        for k in ("all", key[:2]):
            count(by[k], pred[key], gold)
    out = {k: rates(v) for k, v in by.items()}
    out["recall_en_minus_ko"] = out["en"]["recall"] - out["ko"]["recall"]
    return out


def paired(a, b):
    # Shared indices for both languages and both arms, including failures.
    # Preserve positive and negative scenario counts in each resample.
    def parts(pred, i):
        c = Counter()
        for lang in ["en", "ko"]:
            k = f"{lang}{i}"
            count(c, pred[k], DOCS[k][1])
        return (2 * c["tp"], 2 * c["tp"] + c["fp"] + c["fn"])

    values = [[parts(p, i) for i in range(len(CASES))] for p in (a, b)]
    groups = [
        [i for i, row in enumerate(CASES) if bool(row[4]) == flag]
        for flag in (False, True)
    ]
    rng = random.Random(2512)
    deltas = []
    for _ in range(2000):
        ix = [i for group in groups for i in rng.choices(group, k=len(group))]
        x, y = (sum(v[i][0] for i in ix) / sum(v[i][1] for i in ix) for v in values)
        deltas.append(x - y)
    deltas.sort()
    return dict(
        delta=metrics(a)["all"]["f1"] - metrics(b)["all"]["f1"],
        p025=deltas[49],
        p975=deltas[1949],
    )


def run():
    ledger = {}
    for line in (ROOT / "raw.jsonl").read_text().splitlines():
        row = json.loads(line)
        key = (row["model"], row["case"], row["arm"])
        name, doc, arm = key
        if (
            key in ledger
            or name not in PINS
            or doc not in DOCS
            or arm not in ("direct", "retrieval")
            or row["pin"] != PINS[name]
            or row["request"] != digest(payload(name, doc, arm))
        ):
            raise ValueError("inference binding")
        ledger[key] = row
    answers = {
        name: {k: fn(t) for k, (t, _) in DOCS.items()}
        for name, fn in (
            ("scope", rules),
            ("previous", suggestion),
            ("candidate", choice),
        )
    }
    performance = {}
    contrasts = {
        "candidate-previous": paired(answers["candidate"], answers["previous"])
    }
    for name in PINS:
        for arm in ("direct", "retrieval"):
            group = arm + "/" + name
            rows = {k: ledger.get((name, k, arm), {}) for k in DOCS}
            answers[group] = {k: parse(r) for k, r in rows.items()}
            ts = [r["seconds"] for r in rows.values() if r]
            performance[group] = dict(
                calls=len(ts),
                seconds=sum(ts),
                median_s=statistics.median(ts) if ts else None,
                prompt_tokens=sum(
                    (r.get("prompt_eval_count") or 0) for r in rows.values()
                ),
                generated=sum((r.get("eval_count") or 0) for r in rows.values()),
            )
        contrasts[name] = paired(
            answers["retrieval/" + name], answers["direct/" + name]
        )
    work = []
    for key, (text, gold) in DOCS.items():
        votes = {n: answers["direct/" + n][key] for n in PINS}
        for n in queue(text, votes):
            work.append(
                dict(
                    case=key,
                    line=n,
                    matched=n == gold,
                    votes=sum(x == n for x in votes.values()),
                )
            )
    return dict(
        n_calls=len(ledger),
        performance=performance,
        predictions=answers,
        review_only=work,
        metrics={k: metrics(v) for k, v in answers.items()},
        paired_f1=contrasts,
        clinical_use=False,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
