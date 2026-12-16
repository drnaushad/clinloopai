"""
governance.py — Specialist sign-off of rules and hospital approval of the critical-finding list

No rule is fit for patient care until a named specialist has reviewed it.
ClinLoop records that review; it cannot replace it.

  * Each rule has a fingerprint: a hash of its clinical definition (trigger,
    follow-ups, deadline, severity, references) and, for rules decided from
    radiology reports, of the radiology decision code. A sign-off is bound to
    the fingerprint, so any change to the rule makes it "stale" and it must be
    reviewed again.
  * A rule is "approved" once CLINLOOP_SIGNOFF_APPROVALS distinct reviewers
    (default 1) have approved its current fingerprint and nobody's latest
    decision on it is a rejection or a change request.
  * The critical-finding list (config/critical_findings.json, or the file in
    CLINLOOP_CRITICAL_FINDINGS) is approved as a whole, bound to its content hash.
  * Shadow mode: with CLINLOOP_ENFORCE_SIGNOFF=1, loops from rules that are not
    approved are still detected and stored, but kept off the worklist. R035
    (critical findings) additionally needs the approved critical-finding list.

Every review and approval is written to the hash-chained audit log.
"""

import copy
import hashlib
import json
import re
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .clinical_ontology import OBLIGATION_RULES, EventType, ObligationRule
from .radiology import load_critical_findings
from .profile import describe as profile_describe

_RADIOLOGY_SOURCE = os.path.join(os.path.dirname(__file__), "radiology.py")
CRITICAL_FINDINGS_KIND = "critical_findings"
CRITICAL_RULE = "R035"


# Parsed configuration may be reused only after checking exact content bytes.
_FILE_CACHE: Dict[Tuple[str, str], Tuple[Tuple[int, int], object]] = {}


def _cached(kind: str, path: str, load):
    # Metadata is not content identity: same-size edits can retain mtime.
    if kind == "sha256":
        return load(path)
    try:
        stamp = _sha256_file(path)
    except OSError:
        return load(path)
    hit = _FILE_CACHE.get((kind, path))
    if hit and hit[0] == stamp:
        return hit[1]
    value = load(path)
    _FILE_CACHE[(kind, path)] = (stamp, value)
    return value


def _sha256_file(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _radiology_logic_hash() -> str:
    return _cached("sha256", _RADIOLOGY_SOURCE, _sha256_file)


def rule_fingerprint(rule: ObligationRule) -> str:
    """Bind approval to the rule and all shared code that can change its result."""
    definition = {
        "rule_id": rule.rule_id, "name": rule.name, "description": rule.description,
        "trigger_event": rule.trigger_event.value, "trigger_condition": rule.trigger_condition,
        "required_followups": [f.value for f in rule.required_followups],
        "followup_logic": rule.followup_logic, "deadline_days": rule.deadline_days,
        "severity": rule.severity.value, "ltl_formula": rule.ltl_formula,
        "references": rule.references, "evidence_note": rule.evidence_note,
        "patient_outreach": rule.patient_outreach,
    }
    definition["active_configuration"] = configuration_fingerprint()
    if rule.trigger_event == EventType.RADIOLOGY_REPORT:
        definition["radiology_logic"] = _radiology_logic_hash()
    # A change to status normalisation or follow-up matching affects even rules
    # whose catalogue definition is unchanged. Old approvals must not survive it.
    here = os.path.dirname(__file__)
    definition["decision_logic"] = {
        name: _cached("sha256", os.path.join(here, name), _sha256_file)
        for name in _DECISION_SOURCES
    }
    return hashlib.sha256(json.dumps(definition, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


# The code that turns records into obligations. A change to any of these can change which loops open.
_DECISION_SOURCES = ("clinical_ontology.py", "fhir_ingest.py", "radiology.py", "temporal_hypergraph.py",
                     "loop_detector.py", "safety_clock.py", "motifs.py", "guideline_reports.py", "note_reader.py",
                     "ecg.py", "report_text.py", "imaging_fhir.py", "ai_review.py", "profile.py", "second_reader.py",
                     "risk_scorer.py", "basis.py", "document_reader.py", "model_json.py", "closure_scope.py", "source_identity.py")


# Conservative package-wide binding also covers research parsers, transport,
# prompts, graph/store/authorization and new future decision modules. Optional
# capabilities remain disabled by the supported app/release policy.
_DECISION_SOURCES = tuple(sorted(set(_DECISION_SOURCES) | {
    str(p.relative_to(Path(__file__).parent)) for p in Path(__file__).parent.rglob('*.py')
}))

def configuration_fingerprint():
    # Bind supplied ClinLoop settings conservatively; review vote/enforcement
    # policy is evaluated separately and does not alter a medical rule definition. Values (which may
    # include credentials in other deployments) are never returned or logged.
    parts = {k: hashlib.sha256(v.encode('utf8')).hexdigest()
             for k,v in os.environ.items() if k.startswith('CLINLOOP_') and k not in {'CLINLOOP_SIGNOFF_APPROVALS','CLINLOOP_ENFORCE_SIGNOFF'}}
    parts['active_profile'] = profile_describe()
    here=Path(__file__).parent
    parts['bundled_configuration'] = {str(p.relative_to(here)): _sha256_file(str(p))
                                      for p in sorted((here/'config').glob('*.json'))}
    for key in ('CLINLOOP_GUIDELINES','CLINLOOP_CRITICAL_FINDINGS','CLINLOOP_IMAGING_MODELS_CONFIG'):
        path=os.environ.get(key)
        parts[key] = _sha256_file(path) if path else None
    return hashlib.sha256(json.dumps(parts,sort_keys=True,ensure_ascii=False).encode('utf8')).hexdigest()


def ruleset_version() -> str:
    """
    One short identifier for the logic that decides loops: every rule's signed-off definition, the
    guideline registry, the hospital's critical-finding list and the decision code. Stamped on each
    loop and in its "loop_opened" audit entry, so a loop can later be traced to the exact logic that
    raised it (and re-checked after a rule change).
    """
    here = os.path.dirname(__file__)
    parts = [rule_fingerprint(r) for r in OBLIGATION_RULES]
    parts.append(json.dumps(_guidelines(), sort_keys=True, ensure_ascii=False, default=str))
    parts.append(json.dumps(load_critical_findings(), sort_keys=True, ensure_ascii=False, default=str))
    prof = profile_describe()                       # the core profile opens fewer rules and audits two
    parts.append("excluded:" + ",".join(prof["excluded_rules"]) + ";audit:" + ",".join(prof["documentation_audit_rules"]))
    for name in _DECISION_SOURCES:
        path = os.path.join(here, name)
        if os.path.exists(path):
            parts.append(name + ":" + _cached("sha256", path, _sha256_file))
    return "rs-" + hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()[:12]


def approvals_required() -> int:
    try:
        return max(1, int(os.environ.get("CLINLOOP_SIGNOFF_APPROVALS", "1")))
    except ValueError:
        return 1


def enforcement_enabled() -> bool:
    return os.environ.get("CLINLOOP_ENFORCE_SIGNOFF", "").strip().lower() in ("1", "true", "yes", "on")


GUIDELINES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config", "guidelines.json")


def _read_guidelines(path: str) -> Dict:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"guidelines": []}


def _guidelines() -> Dict:
    """The registry, shared and read-only (callers here never change it)."""
    return _cached("json", os.environ.get("CLINLOOP_GUIDELINES") or GUIDELINES_PATH, _read_guidelines)


def load_guidelines() -> Dict:
    """The guideline registry (CLINLOOP_GUIDELINES overrides the bundled one). A copy: safe to edit."""
    return copy.deepcopy(_guidelines())


def _version(text: str) -> Optional[int]:
    """The edition a citation names: its 4-digit year (v2022, 2017, 'Diabetes-2026')."""
    years = [int(y) for y in re.findall(r"(?<!\d)((?:19|20)\d{2})(?!\d)", text or "")]
    return min(years) if years else None


def guideline_alerts(rule: ObligationRule, registry: Optional[Dict] = None) -> List[Dict]:
    """Citations of an older edition than the registry's current one: the rule needs specialist re-review."""
    registry = registry if registry is not None else _guidelines()
    alerts = []
    for g in registry.get("guidelines", []):
        current = _version(str(g.get("current")))
        for ref in rule.references:
            if not re.search(g.get("match") or "^$", ref, re.I):
                continue
            cited = _version(ref)
            if cited and current and cited < current:
                accepted = (g.get("accepted") or {}).get(rule.rule_id)
                alerts.append({"guideline": g["id"], "title": g.get("title"), "cited": cited, "current": current,
                               "current_ref": g.get("current_ref"), "change": g.get("change"),
                               "accepted": accepted, "reference": ref})
    return alerts


def rule_status(rule: ObligationRule, reviews: List[Dict], registry: Optional[Dict] = None) -> Dict:
    current = rule_fingerprint(rule)
    on_current = [r for r in reviews if r["rule_hash"] == current]
    latest_by_reviewer: Dict[str, Dict] = {}
    for r in on_current:                       # reviews come in id order: the last one wins
        latest_by_reviewer[r["reviewer"]] = r
    decisions = [r["decision"] for r in latest_by_reviewer.values()]
    approvers = sorted(name for name, r in latest_by_reviewer.items() if r["decision"] == "approve")
    if "reject" in decisions:
        status = "rejected"
    elif "request_changes" in decisions:
        status = "changes_requested"
    elif len(approvers) >= approvals_required():
        status = "approved"
    elif any(r["decision"] == "approve" for r in reviews if r["rule_hash"] != current) and not on_current:
        status = "stale"                       # approved before, but the rule has changed since
    else:
        status = "pending"
    return {"rule_id": rule.rule_id, "fingerprint": current, "status": status,
            "guideline_alerts": guideline_alerts(rule, registry),
            "approvals": len(approvers), "approvals_required": approvals_required(), "approvers": approvers,
            "reviews": [{k: r[k] for k in ("decision", "reviewer", "specialty", "note", "decided_at", "rule_hash")}
                        for r in reviews]}


def all_rule_statuses(store) -> Dict[str, Dict]:
    by_rule: Dict[str, List[Dict]] = {}
    for r in store.rule_reviews():
        by_rule.setdefault(r["rule_id"], []).append(r)
    registry = _guidelines()
    return {rule.rule_id: rule_status(rule, by_rule.get(rule.rule_id, []), registry) for rule in OBLIGATION_RULES}


def critical_list_status(store) -> Dict:
    active = load_critical_findings()
    approval = store.latest_config_approval(CRITICAL_FINDINGS_KIND)
    if approval is None:
        status = "not_approved"
    elif approval["content_hash"] == active["hash"]:
        status = "approved"
    else:
        status = "changed_since_approval"
    return {"status": status, "content_hash": active["hash"], "source": os.path.basename(active["path"]),
            "custom_list": active["path"] != os.path.join(os.path.dirname(__file__), "config", "critical_findings.json"),
            "name": active["data"].get("name"), "basis": active["data"].get("basis"),
            "findings": active["data"].get("findings", []),
            "approval": ({k: approval[k] for k in ("approver", "title", "note", "decided_at", "content_hash")}
                         if approval else None)}


def summary(store, statuses: Optional[Dict[str, Dict]] = None) -> Dict:
    """``statuses``: all_rule_statuses(store) when the caller already has it (saves computing it twice)."""
    statuses = statuses if statuses is not None else all_rule_statuses(store)
    counts: Dict[str, int] = {}
    for s in statuses.values():
        counts[s["status"]] = counts.get(s["status"], 0) + 1
    critical = critical_list_status(store)
    return {"rules_total": len(statuses), "rules_approved": counts.get("approved", 0), "by_status": counts,
            "approvals_required": approvals_required(), "enforce_signoff": enforcement_enabled(),
            "critical_findings_list": critical["status"], "ruleset_version": ruleset_version(),
            "profile": profile_describe(),
            "paused_rules": sorted(store.paused_rules()),
            "flagged_rules": sorted(rid for rid, m in store.monitor_state().items() if m["state"] == "flagged"),
            "guideline_updates": sorted(r for r, st in statuses.items()
                                        if any(not a["accepted"] for a in st.get("guideline_alerts") or []))}


def visible_loops(store, loops: List[Dict], statuses: Optional[Dict[str, Dict]] = None) -> Tuple[List[Dict], int]:
    """The loops staff see, and how many are held back. Unsigned rules (shadow mode) hide all their loops;
    a rule the monitor paused hides only NEW loops: one someone acknowledged or deferred stays in
    front of them, so work in progress is never taken away."""
    live = live_rule_ids(store, statuses)
    if live is None:
        return loops, 0
    paused = store.paused_rules()
    shown = [l for l in loops if l["rule_id"] in live or (l["rule_id"] in paused and l["workflow_state"] != "new"
                                                         and _signed_off_or_unenforced(store, l["rule_id"], statuses))]
    return shown, len(loops) - len(shown)


def _signed_off_or_unenforced(store, rule_id: str, statuses: Optional[Dict[str, Dict]]) -> bool:
    if not enforcement_enabled():
        return True
    statuses = statuses if statuses is not None else all_rule_statuses(store)
    return statuses.get(rule_id, {}).get("status") == "approved"


def live_rule_ids(store, statuses: Optional[Dict[str, Dict]] = None) -> Optional[set]:
    """Rules allowed on the worklist, or None when every rule is. A rule the monitor paused
    (rule_monitor.py) is out even when sign-off is not enforced; so are the core profile's
    documentation-audit rules (profile.py), which the Quality page reports the next day."""
    from .profile import audit_rules
    paused = store.paused_rules() | audit_rules()
    if not enforcement_enabled():
        return {r.rule_id for r in OBLIGATION_RULES} - paused if paused else None
    statuses = statuses if statuses is not None else all_rule_statuses(store)
    live = {rid for rid, s in statuses.items() if s["status"] == "approved"}
    if critical_list_status(store)["status"] != "approved":
        live.discard(CRITICAL_RULE)
    return live - paused
