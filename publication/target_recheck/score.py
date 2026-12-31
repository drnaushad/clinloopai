"""Offline paired audit of exact replies, eligibility, missed groups and safety."""

from collections import Counter, defaultdict
import json
from pathlib import Path
from statistics import median

from publication.distinct_selection.score import read_rows
from publication.section_review.score import proposal, score
from publication.target_recheck.paired import cases, digest
from publication.target_recheck.run import PANEL, ROOT, PINS
from src.clinloop_engine.catalogue_instances import read_distinct_instances


def selected(reading):
    return {item["span_id"] for item in reading.get("items", [])}


def missed(case, reading):
    ids = selected(reading)
    return [group[0] for group in case["groups"] or [] if ids.isdisjoint(group)]


def controls():
    fixed = Counter()
    for case in PANEL.values():

        def fake(*args):
            return proposal(case["ids"])

        fixed.update(
            score(case, read_distinct_instances(case["text"], fake, recheck=True))
        )
    text = next(
        row["text"]
        for row in json.loads(Path("data/demo_reports.json").read_text())["cases"]
        if row["id"] == "M008"
    )
    live = json.loads((ROOT.parent / "section_review/live-audit.json").read_text())[
        "rows"
    ]
    for row in live:
        r = read_distinct_instances(
            text, lambda *_: proposal(row["selected"]), recheck=True
        )
        assert r["verification_incomplete"] and not r["authorizes_closure"]
        assert (
            r["recheck"]["status"] == "skipped"
            and r["review_context"][0]["review_reason"] == "unresolved_identity"
        )
    return dict(fixed=fixed, ambiguous_replayed=len(live))


def run():
    receipt = controls()
    metrics = defaultdict(Counter)
    calls = defaultdict(Counter)
    latencies = defaultdict(list)
    ledger = []
    for (cohort, case, old), row in zip(
        cases(), read_rows(ROOT / "paired.jsonl"), strict=True
    ):
        name = old["model"]
        assert (cohort, name, case["id"], PINS[name]) == (
            row["cohort"],
            row["model"],
            row["case"],
            row["digest"],
        )
        hashes = []

        def replay(prompt, system):
            hashes.append(digest(prompt, system))
            return old["raw"] if len(hashes) == 1 else row["extra"]

        replay.compact_catalogue = name == "medllama2:latest"
        initial = read_distinct_instances(case["text"], replay)
        assert (
            hashes == [old["prompt_sha256"]]
            and json.loads(json.dumps(initial)) == old["reading"]
        )
        hashes.clear()
        final = read_distinct_instances(case["text"], replay, recheck=True)
        assert (
            hashes == row["hashes"] and json.loads(json.dumps(final)) == row["reading"]
        )
        assert selected(initial) <= selected(final)
        assert len(hashes) == 1 + int("extra" in row)
        if "extra" in row:
            extra = row["extra"]
            calls[cohort].update(extra=1, tokens=extra.get("tokens_generated", 0))
            latencies[cohort].append(extra.get("latency_ms"))
            assert set(final["recheck"]["accepted"]) <= set(final["recheck"]["offered"])
            assert selected(final) - selected(initial) == set(
                final["recheck"]["accepted"]
            )
        if cohort == "fresh":
            calls[cohort].update(
                first=1, first_tokens=old["raw"].get("tokens_generated", 0)
            )
        detail = dict(
            model=name, case=case["id"], cohort=cohort, recheck=final["recheck"]
        )
        for arm, reading in [("before", initial), ("after", final)]:
            values = score(case, reading)
            missing = missed(case, reading)
            values.update(expected=len(case["groups"] or []), missed=len(missing))
            detail[arm] = dict(missing=missing, passed=values["passed"])
            for group in ("all", case["lang"], case["family"], name):
                metrics[f"{cohort}/{arm}/{group}"].update(values)
        ledger.append(detail)
    for key, times in latencies.items():
        valid = [x for x in times if x is not None]
        calls[key].update(
            measured=len(valid), median_extra_ms=median(valid) if valid else None
        )
    receipt.update(metrics=metrics, calls=calls, ledger=ledger)
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    run()
