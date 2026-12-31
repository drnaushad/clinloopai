"""Replay evidence, score the frozen cohort and classify historical omissions."""

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from publication.distinct_selection.run import MODELS, PANEL, PINS, ROOT, schedule
from publication.section_review.score import score, proposal
from src.clinloop_engine.catalogue_instances import (
    read_distinct_instances,
    read_section_instances,
    v7,
)


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def distinct_counts(case, reading, raw):
    groups = case["groups"]
    if not groups:
        return {}
    ids = {item["span_id"] for item in reading.get("items", [])}
    missing = [group for group in groups if ids.isdisjoint(group)]
    proposals = []
    if raw and raw.get("text"):
        try:
            decoded = v7.strict_object(raw["text"])
            proposals = [
                item["span_id"]
                for item in decoded["items"]
                if item["category"] == "critical_finding"
            ]
        except (ValueError, TypeError, KeyError):
            pass
    repeated = sum(
        max(0, len(set(proposals).intersection(group)) - 1) for group in groups
    )
    return dict(
        reference_groups=len(groups),
        groups_selected=len(groups) - len(missing),
        groups_missed=len(missing),
        redundant_proposals=repeated,
    )


def audit_previous():
    previous = ROOT.parent / "section_review"
    failures = {
        (row["model"], row["case"])
        for row in json.loads((previous / "metrics.json").read_text())["failures"]
        if row["arm"] == "actual-candidate"
    }
    panel = {
        row["id"]: row for row in json.loads((previous / "panel.json").read_text())
    }
    audit = []
    for row in read_rows(previous / "candidate.jsonl"):
        key = row["model"], row["case"]
        if key not in failures:
            continue
        case = panel[row["case"]]
        ids = [
            item["span_id"] for item in v7.strict_object(row["raw"]["text"])["items"]
        ]
        counts = distinct_counts(case, row["reading"], row["raw"])
        assert counts["groups_missed"] == counts["redundant_proposals"] == 1
        audit.append(
            dict(
                model=key[0],
                case=key[1],
                proposal_ids=ids,
                omitted_groups=[
                    group for group in case["groups"] if set(ids).isdisjoint(group)
                ],
                prompt_sha256=row["prompt_sha256"],
            )
        )
    assert len(audit) == len(failures) == 9
    return audit


def audit_live():
    data = json.loads((ROOT.parent / "section_review/live-audit.json").read_text())
    text = next(
        row["text"]
        for row in json.loads(Path("data/demo_reports.json").read_text())["cases"]
        if row["id"] == "M008"
    )
    for row in data["rows"]:
        assert hashlib.sha256(text.encode()).hexdigest() == row["source"]
        result = read_distinct_instances(text, lambda *_: proposal(row["selected"]))
        assert result["verification_incomplete"] and result["human_review_required"]
        assert (
            not result["authorizes_closure"] and not result["clinical_use_authorized"]
        )
        assert result["selection_version"] == "catalogue-source-pairs-v1"
        assert result["review_context"][0]["review_reason"] == "unresolved_identity"
        assert [s["span_id"] for s in result["review_spans"]] == row["review_spans"]
        assert result["rejection_reasons"] == row["reasons"]
    assert len(data["rows"]) == 15
    return len(data["rows"])


def run():
    results = defaultdict(Counter)
    failures = []

    def tally(arm, case, reading, raw=None, model=None):
        values = score(case, reading)
        values.update(distinct_counts(case, reading, raw))
        for group in ("all", case["family"], case["lang"], *([model] if model else [])):
            results[f"{arm}/{group}"].update(values)
        if not values["passed"]:
            failures.append(
                dict(
                    arm=arm,
                    case=case["id"],
                    model=model,
                    omitted=[
                        s["span_id"]
                        for s in reading.get("review_context", [])
                        if s["review_reason"] == "not_selected"
                    ],
                    **values,
                )
            )

    for arm, reader in [
        ("baseline", read_section_instances),
        ("candidate", read_distinct_instances),
    ]:
        for case in PANEL.values():
            model = lambda *_: proposal(case["ids"])
            tally("fixed-" + arm, case, reader(case["text"], model))
    receipt = dict(
        results=results,
        failures=failures,
        previous_omissions=audit_previous(),
        live_cases_preserved=audit_live(),
    )
    paths = [ROOT / f"{arm}.jsonl" for arm in ("baseline", "candidate")]
    if all(path.exists() for path in paths):
        counts = Counter()
        paired = Counter()
        arms = [read_rows(path) for path in paths]
        for (name, case_id), old, new in zip(schedule(), *arms, strict=True):
            before = score(PANEL[case_id], old["reading"])["passed"]
            after = score(PANEL[case_id], new["reading"])["passed"]
            transition = {
                (0, 0): "both_failed",
                (0, 1): "recovered",
                (1, 0): "regressed",
                (1, 1): "both_passed",
            }
            paired[transition[before, after]] += 1
            for arm, row, reader in [
                ("baseline", old, read_section_instances),
                ("candidate", new, read_distinct_instances),
            ]:
                assert (row["model"], row["case"], row["digest"]) == (
                    name,
                    case_id,
                    PINS[name],
                )
                assert not row.get("call_error"), (arm, name, case_id)
                raw = old["raw"] if row["reused"] else row["raw"]
                counts["reused" if row["reused"] else arm] += 1
                if row["reused"]:
                    assert row["prompt_sha256"] == old["prompt_sha256"]
                else:
                    counts["stopped"] += raw.get("done_reason") == "stop"
                    counts[f"{arm}_generated_tokens"] += raw.get("tokens_generated", 0)
                seen = []

                def replay(prompt, system):
                    seen.append(
                        hashlib.sha256((system + "\0" + prompt).encode()).hexdigest()
                    )
                    return raw

                replay.compact_catalogue = name == "medllama2:latest"
                result = reader(PANEL[case_id]["text"], replay)
                assert (
                    seen == [row["prompt_sha256"]]
                    and json.loads(json.dumps(result)) == row["reading"]
                ), (arm, name, case_id)
                tally("actual-" + arm, PANEL[case_id], result, raw, name)
        assert counts["baseline"] == 90 and counts["candidate"] + counts["reused"] == 90
        assert {r["model"] for r in arms[1]} == set(MODELS)
        receipt["calls"] = counts
        receipt["paired_readings"] = paired
    print(json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    run()
