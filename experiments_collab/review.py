"""Offline review export. No clinical writes or workflow transitions."""

import json
from .collaborate import cohort, run, MAP
from .specialists import ROOT, digest


def project_review(doc, t):
    if (
        t["id"] != doc["id"]
        or t["source_hash"] != digest(doc)
        or t["graph"]["patient"] != "synthetic-" + doc["id"]
    ):
        raise ValueError("mismatched source")
    if (
        t["authorizes_closure"]
        or t["clinical_use_authorized"]
        or not t["human_review_required"]
    ):
        raise ValueError("scope")
    text = doc["text"]
    links = {}
    evidence = []
    for item in t["evidence"]:
        a, b = item["source_start"], item["source_end"]
        if not (0 <= a < b <= len(text) and text[a:b] == item["quote"]):
            raise ValueError("altered quotation")
        if item["selected"]:
            evidence.append(item)
        if item["linked"]:
            if not item["selected"]:
                raise ValueError("link")
            import hashlib

            links[
                f"{hashlib.sha256(text.encode()).hexdigest()}:{item['category']}:{a}:{b}"
            ] = item
    review = []
    anchored = []
    for edge in t["graph"]["edges"]:
        item = links.get(edge.get("mention"))
        if (
            not item
            or item["category"] != MAP.get(edge["rule"])
            or edge["source"] != "DiagnosticReport/report-" + doc["id"]
            or item["quote"] not in edge["evidence"].splitlines()
        ):
            review.append(edge["id"])
        else:
            anchored.append(edge["id"])
    return dict(
        id=doc["id"],
        source_hash=digest(doc),
        model_failures=t["failed"],
        model_warnings=t["warnings"],
        evidence=evidence,
        unresolved=t["review_only"],
        screened=t["screened"],
        review_only_edge_ids=review,
        source_linked_edge_ids=anchored,
        human_review_required=True,
        authorizes_closure=False,
        clinical_use_authorized=False,
        whole_care_pathway_complete=False,
    )


if __name__ == "__main__":
    docs = cohort()
    data = [project_review(docs[t["id"]], t) for t in run()]
    (ROOT / "review.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    )
