"""Synthetic audit only. Never creates tasks or grants clinical access."""

import json
import re
from experiments_collab.collaborate import MAP, graph
from study.lab import EXPLICIT, risks, assess, digest
from study.scope import CONDITION, scoped
from .gate import ROOT, verify

CANCEL = re.compile(r"(?:biopsy cancel(?:l)?ed|(?:생검|조직검사) 취소)\.", re.I)
GI = re.compile(r"소화기내과 (?:자문|협진|진료) (?:권장|권고)\.")


def referral_review(text):
    # Disjoint actions still require human assessment of clinical dependency.
    lines = text.split("\n")
    if len(lines) != 2 or len(text.encode()) > 6000:
        return set()
    for n, line in enumerate(lines):
        if (
            CANCEL.fullmatch(lines[1 - n])
            and line.endswith(".")
            and (EXPLICIT.fullmatch(line) or GI.fullmatch(line))
        ):
            return {("specialist_referral", n + 1)}
    return set()


def project(doc):
    text = doc["text"]
    if not text or len(text.encode()) > 6000 or risks(text) or CONDITION.search(text):
        return [], "context"
    try:
        mentions = scoped(text)
    except ValueError:
        return [], "mapping"
    if not any(k in MAP.values() for k, _ in mentions):
        return [], "no_graph_candidate"
    g = graph(doc)
    if g["patient"] != "synthetic-" + doc["id"]:
        return [], "identity"
    lines = text.splitlines()
    links = []
    for edge in g["edges"]:
        matches = [(k, n) for k, n in mentions if MAP.get(edge["rule"]) == k]
        decisions = [
            d
            for d in g["detector"]
            if d["rule"] == edge["rule"] and d["trigger"] == edge["trigger"]
        ]
        if (
            len(matches) != 1
            or len(decisions) != 1
            or decisions[0]["abstain"] is not False
            or edge["source"] != "DiagnosticReport/report-" + doc["id"]
        ):
            continue
        k, n = matches[0]
        line = lines[n - 1]
        if (
            not line.strip()
            or text.count(line) != 1
            or edge["evidence"].splitlines().count(line) != 1
        ):
            continue
        links.append([edge["id"], k, n])
    return links, "projected" if links else "unresolved"


def load(name):
    return json.loads((ROOT / name).read_text())


def discovery():
    """Measure marginal review cost, without treating model consensus as truth."""
    votes = {}
    for line in (ROOT / "study/responses.jsonl").read_text().splitlines():
        row = json.loads(line)
        by_arm = votes.setdefault(row["doc"], {})
        if row["arm"] in by_arm:
            raise ValueError("duplicate inference")
        by_arm[row["arm"]] = row
    gold = load("study/reference.json")
    out = []
    for doc in load("study/docs.json"):
        result = assess(doc, votes.pop(digest(doc)))
        arms = {k: set(v) for k, v in result["arms"].items()}
        union = arms["lead"] | arms["second"]
        both = arms["lead"] & arms["second"]
        later = scoped(doc["text"])
        for arm, candidates in (("union", union), ("agreement", both)):
            for k, n in sorted(candidates - arms["extended"]):
                out.append(
                    dict(
                        id=doc["id"],
                        arm=arm,
                        category=k,
                        line=n,
                        flags=result["flags"],
                        captured_by_later_scope=(k, n) in later,
                        matched=[k, n] in gold[doc["id"]],
                    )
                )
    if votes:
        raise ValueError("extra inference")
    return out


def audit():
    verify()
    report = {}
    for folder, docs, labels in (
        ("study", "docs", "reference"),
        ("experiments_collab", "cases", "labels"),
    ):
        cases = load(f"{folder}/{docs}.json")
        gold = load(f"{folder}/{labels}.json")
        rows = []
        for doc in cases:
            links, reason = project(doc)
            raw = graph(doc)["edges"]  # counterfactual audit only
            labels_for_case = gold[doc["id"]]
            rows.append(
                dict(
                    id=doc["id"],
                    raw=len(raw),
                    negative=not labels_for_case,
                    reason=reason,
                    links=links,
                    unmatched=sum([k, n] not in labels_for_case for _, k, n in links),
                )
            )
        report[folder] = rows
    review = []
    for doc in load("study/secondary.json"):
        extra = referral_review(doc["text"]) - scoped(doc["text"])
        if extra:
            review.append(
                dict(
                    id=doc["id"],
                    additions=sorted(extra),
                    unmatched=sum(list(x) not in doc["labels"] for x in extra),
                )
            )
    return dict(
        discovery=discovery(),
        replay=report,
        secondary_review=review,
        clinical_use=False,
    )


if __name__ == "__main__":
    print(json.dumps(audit(), indent=1))
