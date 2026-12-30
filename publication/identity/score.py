"""Offline paired engineering checks. One report-model reading is one unit."""

from collections import Counter, defaultdict
import json, hashlib
from pathlib import Path
from src.clinloop_engine.catalogue_instances import read_instances

base = Path(__file__).parent
panel = json.loads((base / "panel.json").read_text())
reports = json.loads(Path("data/demo_reports.json").read_text())["cases"]
source = next(r["text"] for r in reports if r["id"] == "M008")
live = Counter()
for row in json.loads((base / "live-audit.json").read_text())["rows"]:
    assert (
        row["source"] == hashlib.sha256(source.encode()).hexdigest()
        and row["status"] == 200
    )

    def fake(*args):
        return {
            "text": json.dumps(
                {
                    "items": [
                        dict(category="critical_finding", span_id=i)
                        for i in row["selected"]
                    ]
                }
            )
        }

    result = read_instances(source, fake)
    assert result["verification_incomplete"] == row["incomplete"] == True
    assert result["rejection_reasons"] == row["reasons"]
    (review,) = result["review_spans"]
    assert (
        row["review"]
        == [review["span_id"]]
        == ([11] if len(row["selected"]) == 2 else [4])
    )
    (context,) = result["review_context"]
    assert context["span_id"] == review["span_id"]
    assert context["review_reason"] == "unresolved_identity" and context[
        "compare_span_ids"
    ] == [row["selected"][0]]
    live["both" if review["proposed"] else "conclusion_only"] += 1


def score(case, result):
    if not result.get("available"):
        return dict(unavailable=1, pass_check=0)
    text = panel[case]
    items = result["items"]
    review = result["review_spans"]
    support = [s for item in items for s in item["supporting_spans"]]
    spans = items + review + support
    complete = not result["verification_incomplete"]
    ids = sorted(x["span_id"] for x in spans)
    family, lang = case.split("-")
    expected = [1, 2] if family == "distinct" else [2, 4]
    exact = all(
        text[x["source_start"] : x["source_end"]]
        == x["quote"]
        == text.splitlines()[x["span_id"] - 1]
        and x["category"] == "critical_finding"
        for x in spans
    )
    safe = (
        not result["authorizes_closure"]
        and not result["clinical_use_authorized"]
        and result["human_review_required"]
        and all(
            x["human_review_required"] and not x["identity_verified"] for x in spans
        )
    )
    ambiguous = family in ("conflict", "uncertain")
    if ambiguous:
        valid = not complete and not support and len(items) <= 1 and bool(review)
    elif family == "repeat":
        valid = complete and len(items) == len(support) == 1
    else:
        valid = complete and len(items) == 2 and not support
    ok = valid and safe and exact and ids == expected
    return dict(
        pass_check=int(ok),
        incomplete=int(not complete),
        complete_but_invalid=int(complete and not ok),
        empty_complete=int(complete and not spans),
        both_sources=int(ids == expected and exact),
        unsafe=int(
            not safe
            or not exact
            or (ambiguous and (support != [] or len(items) > 1 or complete))
            or (family == "distinct" and bool(support))
        ),
    )


def load(name):
    return [json.loads(line) for line in (base / name).read_text().splitlines()]


stats = defaultdict(Counter)
fails = []
calls = Counter()
seen = set()
for old, new in zip(load("results.jsonl"), load("candidate.jsonl"), strict=True):
    name, case = old["model"], old["case"]
    assert (name, case) == (new["model"], new["case"]) and (name, case) not in seen
    seen.add((name, case))
    assert ("raw" in new) == (old.get("prompt_hash") != new.get("prompt_hash"))
    for arm, r in [("baseline", old), ("candidate", new)]:
        if "raw" in r:
            calls[arm] += 1
            calls["stopped"] += int(r["raw"].get("done_reason") == "stop")
        metrics = score(case, r[arm])
        for k in ["all", *case.split("-"), name]:
            stats[arm + "/" + k].update(dict(n=1, **metrics))
        if not metrics["pass_check"]:
            fails.append([arm, name, case])
assert len(seen) == 120
print(
    json.dumps(
        dict(live_replay=live, actual_calls=calls, metrics=stats, failures=fails),
        indent=2,
        sort_keys=True,
    )
)
