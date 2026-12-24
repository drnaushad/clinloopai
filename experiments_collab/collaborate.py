"""Offline projection only. Model votes cannot enter the clinical event stream."""

import json
from datetime import datetime, timedelta
from collections import defaultdict
from .specialists import ROLE, PINS, FOCUS, ROOT, binding, digest

CASES = "effba8c31acdc681a0223f30cfd6d662c0672c330bab7b66e3daee65a7fe2919"
from src.clinloop_engine import catalogue_instances as reader
from src.clinloop_engine.fhir_ingest import bundle_to_events
from src.clinloop_engine.loop_detector import ClinLoopDetector
from src.clinloop_engine.temporal_hypergraph import DynamicTemporalHypergraph


def cohort():
    docs = json.loads((ROOT / "cases.json").read_text())
    if digest(docs) != CASES:
        raise ValueError("cohort changed")
    return {d["id"]: d for d in docs}


def key(i):
    return i["category"], i["span_id"]


def verify(text, pairs):
    raw = json.dumps({"items": [dict(category=k, span_id=n) for k, n in sorted(pairs)]})
    return reader.read_instances(text, lambda *_: {"text": raw})


def replay(doc, row):
    name = row["name"]
    if (
        row["id"] != doc["id"]
        or name not in ROLE
        or row["binding"] != binding(doc, name)
        or row["checksum"] != digest({k: v for k, v in row.items() if k != "checksum"})
    ):
        raise ValueError("input mismatch")
    if row["ok"] is not True or row["stop"] not in (None, "stop"):
        return None

    def saved(prompt, system):
        if FOCUS[ROLE[name]]:
            system += "\n" + FOCUS[ROLE[name]]
        if row["prompt"] != digest([system, prompt]):
            raise ValueError("prompt mismatch")
        return {"text": row["raw"], "model": name}

    saved.compact_catalogue = name == "medllama2:latest"
    b = reader.read_instances(doc["text"], saved)
    if (
        not b["available"]
        or b["authorizes_closure"]
        or b["clinical_use_authorized"]
        or not b["human_review_required"]
    ):
        return None
    return b


def graph(doc):
    pid = "synthetic-" + doc["id"]
    src = "report-" + doc["id"]
    instant = datetime.fromisoformat(doc["date"] + "T09:00:00+00:00")
    report = dict(
        resourceType="DiagnosticReport",
        id=src,
        status="final",
        meta={"versionId": doc["revision"]},
        subject={"reference": "Patient/" + pid},
        effectiveDateTime=instant.isoformat(),
        conclusion=doc["text"],
        category=[
            {
                "coding": [
                    {"code": "PAT" if doc["report_type"] == "pathology" else "RAD"}
                ]
            }
        ],
    )
    events, _ = bundle_to_events([dict(resourceType="Patient", id=pid), report])
    if set(events) != {pid} or not events[pid]:
        raise ValueError("unmapped patient")
    asof = instant + timedelta(days=1)
    h = DynamicTemporalHypergraph(evaluation_time=asof)
    h.build_from_patient_trajectory(events[pid])
    dets = ClinLoopDetector(evaluation_time=asof).process_patient(
        "synthetic", pid, events[pid]
    )
    edges = []
    for e in h.get_all_loops():
        node = e.trigger_node
        if (
            node.patient_id != pid
            or node.timestamp > h.evaluation_time
            or e.actual_followup_nodes
            or e.is_complete
        ):
            raise ValueError("unexpected trajectory")
        edges.append(
            dict(
                id=digest([doc, e.edge_id]),
                rule=e.obligation_rule.rule_id,
                trigger=node.node_id,
                source=node.source,
                time=node.timestamp.isoformat() + "Z",
                deadline=e.deadline.isoformat() + "Z" if e.deadline else None,
                evidence=node.details.get("evidence_span", ""),
                expected=e.expected_followup_types,
            )
        )
    return dict(
        patient=pid,
        as_of=asof.isoformat(),
        edges=edges,
        detector=[
            dict(
                rule=d.rule_id,
                trigger=d.trigger_event_id,
                status=d.loop_status,
                abstain=d.should_abstain,
            )
            for d in dets
        ],
    )


def consensus(voters):
    roles = {ROLE[n] for n in voters}
    return "medical" in roles and bool(roles & {"language", "structure", "reasoning"})


# Narrow mapping only. Shared workup codes are not proof of referral.
MAP = {
    "R035": "critical_finding",
    "R036": "biopsy_or_workup",
    "R009": "abnormal_pathology",
    **{f"R03{i}": "imaging_followup" for i in range(4)},
}


def project(doc, rows):
    if doc != cohort().get(doc["id"]):
        raise ValueError("not a frozen case")
    text = doc["text"]
    g = graph(doc)
    empty = verify(text, [])
    if not empty["available"]:
        raise ValueError("unreadable source")
    pool = {
        key(i): i for i in empty["review_spans"] if i.get("reason") != "generic_alert"
    }
    deterministic = verify(text, pool)
    candidates = {key(i): i for i in deterministic["items"]}
    # Preserve every detector output. Link only a unique exact, contiguous
    # source mention in the same report. An edge is never proof of target identity.
    anchored = set()
    for edge in g["edges"]:
        cat = MAP.get(edge["rule"])
        matches = [
            k
            for k, item in pool.items()
            if k[0] == cat and item["quote"].rstrip(".") in edge["evidence"]
        ]
        if (
            len(matches) == 1
            and matches[0] in candidates
            and edge["source"] == "DiagnosticReport/report-" + doc["id"]
            and any(
                d["rule"] == edge["rule"] and d["trigger"] == edge["trigger"]
                for d in g["detector"]
            )
        ):
            edge["mention"] = candidates[matches[0]]["mention_id"]
            anchored.add(matches[0])
    views = {}
    warnings = {}
    votes = defaultdict(list)
    failed = []
    seen = set()
    for r in rows:
        name = r["name"]
        if name in seen:
            raise ValueError("duplicate model")
        seen.add(name)
        b = replay(doc, r)
        if b is None:
            failed.append(name)
            continue
        if b["verification_incomplete"]:
            warnings[name] = dict(
                rejected=b["rejected_proposals"],
                unresolved=[key(x) for x in b["review_spans"]],
            )
        views[name] = sorted(key(i) for i in b["items"])
        for k in views[name]:
            if k not in pool:
                raise ValueError("unsupported source")
            votes[k].append(name)
    failed = sorted(set(failed) | (set(ROLE) - seen))
    lead = "exaone4.5:33b" if doc["lang"] == "ko" else "medgemma:27b"
    agreed = {k for k, v in votes.items() if consensus(v)}

    def resolve(keys):
        b = verify(text, keys)
        if not b["available"]:
            raise ValueError("verification failed")
        return {key(i) for i in b["items"]}

    specialist = resolve(agreed)
    # Candidates discarded by joint identity checks can never be reinstated by votes.
    hybrid = anchored | (specialist & set(candidates))
    evidence = []
    for k, item in sorted(pool.items()):
        evidence.append(
            dict(
                **item,
                models=sorted(votes[k]),
                selected=k in hybrid,
                linked=k in anchored,
            )
        )
    return dict(
        id=doc["id"],
        source_hash=digest(doc),
        graph=g,
        evidence=evidence,
        failed=failed,
        review_only=[i for i in empty["review_spans"] if key(i) not in hybrid],
        screened=empty["screened"],
        human_review_required=True,
        authorizes_closure=False,
        clinical_use_authorized=False,
        warnings=warnings,
        models=views,
        arms=dict(
            deterministic=sorted(candidates),
            lead=views.get(lead, []),
            specialists=sorted(specialist),
            graph_anchored=sorted(anchored),
            hybrid=sorted(hybrid),
        ),
    )


def run():
    docs = cohort()
    groups = defaultdict(list)
    for r in map(json.loads, (ROOT / "outputs.jsonl").read_text().splitlines()):
        if r["id"] not in docs:
            raise ValueError("foreign case")
        groups[r["id"]].append(r)
    return [project(d, groups[k]) for k, d in docs.items()]


if __name__ == "__main__":
    (ROOT / "traces.json").write_text(json.dumps(run(), indent=1, ensure_ascii=False))
