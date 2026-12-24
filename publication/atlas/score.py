"""Synthetic line-level scoring. No model output can change graph state."""

from collections import Counter, defaultdict
from hashlib import sha256
import json, re
from statistics import median
from study.scope import scoped
from .cohort import reports
from .model_run import DOCS, ROOT, PINS, request, digest


def count(c, p, g):
    c["docs"] += 1
    c["available"] += int(p is not None)
    c["tp"] += int(p == g and g != 0)
    c["fp"] += int(bool(p) and p != g)
    c["fn"] += int(g != 0 and p != g)
    c["negative"] += int(g == 0)


def rates(c):
    t, f, m = c["tp"], c["fp"], c["fn"]
    return dict(
        c,
        precision=t / (t + f) if t + f else None,
        recall=t / (t + m) if t + m else None,
        f1=2 * t / (2 * t + f + m) if 2 * t + f + m else None,
    )


def rules(text):
    try:
        values = [n for k, n in scoped(text) if k == "specialist_referral"]
        return None if len(values) > 1 else next(iter(values), 0)
    except ValueError:
        return None


def large():
    buckets = defaultdict(Counter)
    fingerprint = sha256()
    errors = defaultdict(list)
    for i, lang, f, s, text, g in reports():
        p = rules(text)
        for group in ("all", lang, f"{lang}/form{f}", f"{lang}/specialty{s}"):
            count(buckets[group], p, g)
        fingerprint.update(
            json.dumps([i, lang, text, g, p], ensure_ascii=False).encode() + b"\n"
        )
        if p != g:
            errors[f"{lang}/{g}/{p}"].append(i)
    return dict(
        sha256=fingerprint.hexdigest(),
        metrics={k: rates(v) for k, v in buckets.items()},
        errors=errors,
    )


def parse(row):
    if (
        row.get("done") is not True
        or row.get("done_reason") != "stop"
        or "error" in row
    ):
        return None
    raw = row.get("response")
    if type(raw) is str and re.fullmatch("[012]", raw.strip()):
        return int(raw.strip())
    return None


def compare():
    rows = {}
    for line in (ROOT / "calls.jsonl").read_text().splitlines():
        r = json.loads(line)
        key = (r["model"], r["case"])
        if key in rows:
            raise ValueError("duplicate")
        rows[key] = r
    result = {}
    for name in ["scoped", *PINS]:
        counts = defaultdict(Counter)
        answers = {}
        times = []
        tokens = Counter()
        for key, text, g in DOCS:
            if name == "scoped":
                p = rules(text)
            else:
                row = rows.pop((name, key), None)
                p = None
                if row is not None:
                    if row["pin"] != PINS[name] or row["request"] != digest(
                        request(name, text)
                    ):
                        raise ValueError("binding")
                    p = parse(row)
                    times.append(row["seconds"])
                    for tok in ("eval_count", "prompt_eval_count"):
                        if type(row.get(tok)) is int:
                            tokens[tok] += row[tok]
            answers[key] = p
            for group in ("all", key[:2]):
                count(counts[group], p, g)
        result[name] = dict(
            metrics={k: rates(v) for k, v in counts.items()},
            answers=answers,
            calls=len(times),
            tokens=tokens,
            median_seconds=median(times) if times else None,
        )
    if rows:
        raise ValueError("unknown calls")
    return result


if __name__ == "__main__":
    import sys

    print(json.dumps({"large": large, "compare": compare}[sys.argv[1]](), indent=1))
