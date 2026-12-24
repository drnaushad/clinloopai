"""Two synthetic T07 trajectories. Never exchange or apply these states clinically."""

import json, sys
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from src.clinloop_engine.research_pipeline import analyse_snapshot


def run():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
    try:
        from t07_cases import make_case, SOURCE, AS_OF
    finally:
        sys.path.pop(0)
    results = {}
    for lang, variant in [("en", "one_procedure_both"), ("ko", "korean")]:
        b = make_case(variant)[2]
        original = [r["resource"] for r in b["entry"]]
        proc = next(r for r in original if r["resourceType"] == "Procedure")
        note = next(r for r in original if r["id"] == "notep1")
        index = [r for r in original if r is not proc and r is not note]

        def sample(target):
            p, n = deepcopy([proc, note])
            for r in (p, n):
                r["id"] += target
                r["extension"] = [
                    x
                    for x in r["extension"]
                    if not x["url"].endswith(":target")
                    or x["valueReference"]["reference"] == "BodyStructure/" + target
                ]
            p["report"][0]["reference"] = "DiagnosticReport/" + n["id"]
            if target == "B":
                p["performedDateTime"] = n["issued"] = "2026-11-14T12:00:00Z"
            return [p, n]

        a, b = sample("A"), sample("B")
        snapshots = {}

        def probe(name, add):
            rows = index + add

            def build(resources):
                bundle = {
                    "resourceType": "Bundle",
                    "type": "collection",
                    "entry": [{"resource": r} for r in resources],
                }
                return analyse_snapshot(bundle, SOURCE, "p", as_of=AS_OF).to_dict()

            s = build(rows)
            assert build(list(reversed(rows))) == s and not s["authorizes_closure"]
            (row,) = s["detector"]["rows"]
            assert len(row["required_mentions"]) == 2 and not row["authorizes_closure"]
            control = any(
                r["resourceType"] == "Procedure"
                and r["status"] == "completed"
                and "2026-11-01" <= r["performedDateTime"] <= AS_OF.isoformat()
                for r in rows
            )
            snapshots[name] = {
                k: row[k]
                for k in (
                    "obligation_id",
                    "status",
                    "covered_mentions",
                    "missing_mentions",
                )
            }
            snapshots[name]["any_procedure_control"] = control

        probe("index", [])
        probe("a", a)
        probe("b", b)
        probe("both", a + b)
        q = deepcopy(b)
        for r in q:
            r.update(status="entered-in-error", meta={"versionId": "2"})
        probe("withdraw_b", a + q)
        for mode in (
            "generic",
            "other_side",
            "other_target",
            "earlier",
            "future",
            "void",
        ):
            p, n = deepcopy([proc, note])
            if mode == "generic":
                p["extension"] = [
                    x for x in p["extension"] if not x["url"].endswith(":target")
                ]
            if mode == "void":
                p["status"] = "entered-in-error"
            if mode == "earlier":
                p["performedDateTime"] = "2026-08-01T00:00:00Z"
            if mode == "future":
                p["performedDateTime"] = "2027-03-01T00:00:00Z"
            for x in p["extension"]:
                if mode == "other_side" and x["url"].endswith(":laterality"):
                    x["valueCode"] = "right"
                if mode == "other_target" and x["url"].endswith(":target"):
                    x["valueReference"]["reference"] = "BodyStructure/C"
            probe(mode, [p, n])
        assert len({r["obligation_id"] for r in snapshots.values()}) == 1
        assert {k for k, v in snapshots.items() if v["status"] == "supported"} == {
            "both"
        }
        for k in ("a", "b", "withdraw_b"):
            assert snapshots[k]["status"] == "partial"
        assert (
            snapshots["a"]["missing_mentions"]
            == snapshots["b"]["covered_mentions"]
            == snapshots["withdraw_b"]["missing_mentions"]
        )
        results[lang] = snapshots
    return results


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
