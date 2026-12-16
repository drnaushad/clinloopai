"""Validate the frozen bilingual T13 cohort without reading model outputs."""
import hashlib
import json
from pathlib import Path

from references import item
from src.validation.reference_integrity import (
    digest, evaluate_reference, freeze_predictions, freeze_reference,
)

HERE = Path(__file__).resolve().parent


def read(name: str) -> dict:
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def checks() -> dict:
    packet = read("frozen-reference-sealed.json")
    manifest = read("frozen-manifest.json")
    assert freeze_reference(packet) == manifest
    docs = {d["id"]: d for d in packet["documents"]}
    refs = {c["id"]: c for c in packet["cases"]}
    counts = {}
    for partition, filename, expected in [
        ("development", "development.json", 1),
        ("evaluation", "evaluation-input-sealed.json", 5),
    ]:
        cohort = read(filename)["cases"]
        assert sorted(c["id"] for c in cohort) == manifest["eligible_case_ids"][partition]
        languages = {lang: sum(c["language"] == lang for c in cohort) for lang in ("en", "ko")}
        assert languages == {"en": expected, "ko": expected}
        instances = []
        for c in cohort:
            cid = c["id"]
            assert c["split"] == partition
            assert len(c["documents"]) == 1
            doc = c["documents"][0]
            assert doc["text"] == docs[cid]["text"]
            assert doc["version"] == docs[cid]["version"]
            assert doc["local_id"] == docs[cid]["document_group"]
            assert c["patient"] == docs[cid]["patient"]
            assert c["language"] == docs[cid]["language"]
            assert c["template_family"] == refs[cid]["template_family"]
            assert ("reference_instances" in c) == (partition == "development")
            for r in refs[cid]["reference"]["instances"]:
                label = r["finding"].rsplit(":authored-label:", 1)[1] if r["finding"] else None
                assert item(c, r["id"], label, r["episode"], r["action"], r["deadline"]) == r
                instances.append(r)
        empty = {"empty": {}, "unrun": {c["id"]: {"status": "unrun", "instances": []} for c in cohort}}
        scored = evaluate_reference(packet, manifest, empty, freeze_predictions(empty, manifest),
                                    partition=partition, reps=100, seed=42)
        for arm in scored["metrics"]["arms"].values():
            assert arm["denominators"]["eligible_cases"] == len(cohort)
            assert arm["denominators"]["reference_instances"] == len(instances)
            assert arm["metrics"]["fn"] == len(instances)
            assert arm["metrics"]["tp"] == arm["metrics"]["fp"] == 0
        counts[partition] = dict(cases=len(cohort), language_cases=languages, instances=len(instances),
            unknown_identity_instances=sum(r["episode"] is None or r["finding"] is None for r in instances),
            empty_prediction_fn=len(instances))
    return counts


if __name__ == "__main__":
    summary = read("freeze-receipt.json")
    for name, sha in summary["file_sha256"].items():
        assert hashlib.sha256((HERE / name).read_bytes()).hexdigest() == sha
    assert digest(read("frozen-manifest.json")) == summary["canonical_manifest_sha256"]
    assert digest(read("frozen-reference-sealed.json")) == summary["canonical_packet_sha256"]
    counts = checks()
    assert summary["counts"] == counts
    print(json.dumps(counts))
