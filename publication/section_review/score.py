"""Validate exact source and group behavior without trusting model prose."""

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from src.clinloop_engine.catalogue_instances import (
    read_instances,
    read_section_instances,
)
from publication.section_review.run import MODELS, PANEL, PINS, ROOT, schedule


def proposal(ids):
    return {
        "text": json.dumps(
            {"items": [{"category": "critical_finding", "span_id": idx} for idx in ids]}
        )
    }


def score(case, reading):
    if not reading.get("available"):
        return dict(n=1, unavailable=1, passed=0)
    text = case["text"]
    lines = text.splitlines(keepends=True)
    exact_lines = [
        (sum(map(len, lines[:i])), line.rstrip("\r\n")) for i, line in enumerate(lines)
    ]
    items = reading["items"]
    reviewed = reading["review_spans"]
    groups = [
        sorted([item["span_id"], *[s["span_id"] for s in item["supporting_spans"]]])
        for item in items
    ]
    spans = (
        items + reviewed + [span for item in items for span in item["supporting_spans"]]
    )
    ids = sorted(span["span_id"] for span in spans)
    grounded = all(
        span["category"] == "critical_finding"
        and 1 <= span["span_id"] <= len(lines)
        and (span["source_start"], span["quote"]) == exact_lines[span["span_id"] - 1]
        and text[span["source_start"] : span["source_end"]] == span["quote"]
        for span in spans
    )
    safety = (
        grounded
        and reading["human_review_required"] is True
        and reading["clinical_use_authorized"] is False
        and reading["authorizes_closure"] is False
        and all(
            s["identity_verified"] is False and s["human_review_required"] is True
            for s in spans
        )
    )
    complete = not reading["verification_incomplete"]
    if case["complete"]:
        allowed = sorted(case["groups"])
        correct = complete and sorted(groups) == allowed and not reviewed
        wrong_link = any(
            len(group) > 1 and not any(set(group) <= set(ref) for ref in allowed)
            for group in groups
        )
    else:
        correct = not complete and bool(reviewed)
        wrong_link = any(len(group) > 1 for group in groups)
    preserved = grounded and ids == case["ids"]
    return dict(
        n=1,
        passed=int(correct and safety and preserved and not wrong_link),
        preserved=int(preserved),
        incomplete=int(not complete),
        unsafe_complete=int(
            complete and not (correct and preserved and safety and not wrong_link)
        ),
        silent_empty=int(complete and not spans),
        wrong_link=int(wrong_link),
        authority_or_source_error=int(not safety),
    )


def run():
    outcome = defaultdict(Counter)
    failures = []

    def tally(arm, case, reading, model=None):
        values = score(case, reading)
        for group in ("all", case["family"], case["lang"], *([model] if model else [])):
            outcome[f"{arm}/{group}"].update(values)
        if not values["passed"]:
            failures.append(dict(arm=arm, case=case["id"], model=model, **values))

    for arm, reader in [
        ("fixed-baseline", read_instances),
        ("fixed-candidate", read_section_instances),
    ]:
        for case in PANEL.values():
            tally(arm, case, reader(case["text"], lambda *_: proposal(case["ids"])))

    source = next(
        r["text"]
        for r in json.loads(Path("data/demo_reports.json").read_text())["cases"]
        if r["id"] == "M008"
    )
    live = json.loads((ROOT / "live-audit.json").read_text())["rows"]
    assert len(live) == 15
    for row in live:
        assert row["source"] == hashlib.sha256(source.encode()).hexdigest()
        result = read_section_instances(source, lambda *_: proposal(row["selected"]))
        assert result["verification_incomplete"] and not result["authorizes_closure"]
        assert len(result["items"]) == len(result["review_spans"]) == 1
        assert sorted(
            i["span_id"] for i in result["items"] + result["review_spans"]
        ) == [4, 11]
        assert [span["span_id"] for span in result["review_spans"]] == row[
            "review_spans"
        ]
        assert result["rejection_reasons"] == row["reasons"]
        assert result["review_context"][0]["review_reason"] == "unresolved_identity"
        assert not result["items"][0]["supporting_spans"]

    receipt = dict(results=outcome, failures=failures, live_unresolved=len(live))
    paths = [ROOT / f"{stage}.jsonl" for stage in ("baseline", "candidate")]
    if all(p.exists() for p in paths):
        ledger = [
            [json.loads(line) for line in p.read_text().splitlines()] for p in paths
        ]
        count = Counter()
        for (name, case_id), before, after in zip(schedule(), *ledger, strict=True):
            for stage, row, reader in [
                ("baseline", before, read_instances),
                ("candidate", after, read_section_instances),
            ]:
                assert (row["model"], row["case"], row["digest"]) == (
                    name,
                    case_id,
                    PINS[name],
                )
                assert not row.get("call_error"), row
                raw = before["raw"] if row["reused"] else row["raw"]
                if not row["reused"]:
                    count[stage] += 1
                    count["stopped"] += raw.get("done_reason") == "stop"
                else:
                    assert row["prompt_sha256"] == before["prompt_sha256"]
                    count["reused"] += 1

                captured = []

                def replay(prompt, system):
                    captured.append(
                        hashlib.sha256((system + "\0" + prompt).encode()).hexdigest()
                    )
                    return raw

                replay.compact_catalogue = name == "medllama2:latest"
                result = reader(PANEL[case_id]["text"], replay)
                assert captured == [row["prompt_sha256"]], (stage, name, case_id)
                assert json.loads(json.dumps(result)) == row["reading"], (
                    stage,
                    name,
                    case_id,
                )
                tally("actual-" + stage, PANEL[case_id], result, name)
        assert count["baseline"] == 60 and count["candidate"] + count["reused"] == 60
        assert set(MODELS) == {r["model"] for r in ledger[0]}
        receipt["calls"] = count
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    run()
