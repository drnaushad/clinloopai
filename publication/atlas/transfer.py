"""Exercise the existing pipeline on a small, separate set of FHIR fixtures."""

import json, sys
from pathlib import Path
from src.clinloop_engine.research_pipeline import analyse_snapshot
from src.clinloop_engine.source_identity import SourceIdentity

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))
try:
    from t07_cases import make_case, AS_OF
finally:
    sys.path.pop(0)

MODES = (
    "full",
    "incomplete",
    "wrong_episode",
    "retraction",
    "one_target",
    "wrong_target",
    "shipping",
    "unknown_time",
)


def run():
    rows = []
    for site in range(8):
        source = SourceIdentity(
            f"atlas-{site}", "ehr", (f"https://s{site}.synthetic.invalid/fhir",)
        )
        for lang, fixture in (("en", "one_procedure_both"), ("ko", "korean")):
            for mode in MODES:
                bundle = make_case(fixture)[2]
                proc = next(
                    x["resource"]
                    for x in bundle["entry"]
                    if x["resource"]["resourceType"] == "Procedure"
                )
                note = next(
                    x["resource"]
                    for x in bundle["entry"]
                    if x["resource"]["id"] == "notep1"
                )
                if mode == "wrong_episode":
                    for r in (proc, note):
                        r["encounter"] = {"reference": "Encounter/old"}
                if mode == "retraction":
                    proc.update(status="entered-in-error", meta={"versionId": "2"})
                if mode == "shipping":
                    proc["status"] = "not-done"
                    note["conclusion"] = (
                        "Specimen shipped." if lang == "en" else "검체 발송."
                    )
                if mode == "unknown_time":
                    proc.pop("performedDateTime")
                for r in (proc, note):
                    if mode == "one_target":
                        r["extension"] = [
                            x
                            for x in r["extension"]
                            if x.get("valueReference", {}).get("reference")
                            != "BodyStructure/B"
                        ]
                    if mode == "wrong_target":
                        for x in r["extension"]:
                            if (
                                x.get("valueReference", {}).get("reference")
                                == "BodyStructure/B"
                            ):
                                x["valueReference"]["reference"] = "BodyStructure/C"

                def snapshot():
                    return analyse_snapshot(
                        bundle,
                        source,
                        "p",
                        as_of=AS_OF,
                        source_complete=mode != "incomplete",
                    ).to_dict()

                snap = snapshot()
                bundle["entry"].reverse()
                if snapshot() != snap or snap["authorizes_closure"]:
                    raise ValueError("unsafe projection")
                (row,) = snap["detector"]["rows"]
                rows.append(
                    dict(
                        site=site,
                        language=lang,
                        mode=mode,
                        id=row["obligation_id"],
                        status=row["status"],
                        covered=len(row["covered_mentions"]),
                        missing=len(row["missing_mentions"]),
                    )
                )
    return rows


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
