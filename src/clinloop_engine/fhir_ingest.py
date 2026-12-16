"""
fhir_ingest.py — HL7 FHIR R4 → ClinLoop event adapter

Converts a FHIR R4 Bundle (or a list of resources) from a hospital's
read-only FHIR endpoint into the per-patient event lists the detection
engine consumes.

Design principles:
  * Status is preserved, never assumed. A booked Appointment becomes a
    "scheduled" event, which does NOT close a loop; only fulfilled /
    completed resources do ("click ≠ closure").
  * Every mapping decision is recorded on the event (`details["mapping"]`
    and, for text extraction, `details["evidence_span"]`) so a clinician can
    audit why an event was classified the way it was.
  * Text extraction is deliberately conservative and rule-based. When a
    hospital codes a concept differently, it should set the explicit
    ClinLoop extension (CLINLOOP_EVENT_TYPE_URL) rather than rely on text.

Supported resources: Observation, DiagnosticReport, ServiceRequest,
Appointment, Communication, Encounter, MedicationRequest, Procedure, Condition.
"""

import os
import contextvars
import math
import re
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .clinical_ontology import (
    EventType, is_fulfilling_status,
)
from .ai_review import apply_ai_review
from .imaging_fhir import (
    CLINLOOP_TAG_SYSTEM, DEFAULT_AI_THRESHOLD, DICOM_MODALITY, OCR_CONFIDENCE_URL, REGULATORY_URL,
    ai_finding_key, dicom_regions, norm_ref, regulatory_unverified, study_uid_from,
)
from .motifs import ANTICOAGULANT_NAMES, apply_patterns
from .note_reader import analyte_of, find_plans, plan_label, specialty_of, MODALITY_EVENTS
from .radiology import _CHEST_CT, _LIVER, decide_obligations, map_radiology_report
from .report_text import affirmed as _affirmed, first_affirmed as _first_affirmed
from .report_text import not_negated as _not_negated, span as _span
from .safety_clock import normalize_timestamp

# Explicit override: any resource may carry
#   {"url": CLINLOOP_EVENT_TYPE_URL, "valueCode": "<EventType value>"}
CLINLOOP_EVENT_TYPE_URL = "https://clinloopai.app/fhir/StructureDefinition/event-type"

INTERPRETATION_SYSTEM = "http://terminology.hl7.org/CodeSystem/v3-ObservationInterpretation"

# v3 ObservationInterpretation → ClinLoop flag
INTERPRETATION_FLAGS = {
    "HH": "CRITICAL", "LL": "CRITICAL", "AA": "CRITICAL",
    "H": "HIGH", "HU": "HIGH", "L": "LOW", "LU": "LOW",
    "A": "ABNORMAL", "POS": "ABNORMAL", "DET": "ABNORMAL",
    "N": "NORMAL", "NEG": "NORMAL", "ND": "NORMAL",
    "HX": "CRITICAL", "LX": "CRITICAL",        # above / below the absolute (panic) limit
}

# LOINC codes used for condition inference. Verify against the local
# laboratory's LOINC mapping before deployment.
LOINC_FIT = {"29771-3", "57905-2", "56490-6", "56491-4"}
LOINC_TSH = {"3016-3"}
LOINC_HBA1C = {"4548-4", "17856-6"}
LOINC_PSA = {"2857-1"}
LOINC_INR = {"6301-6", "34714-6"}
LOINC_HCV_AB = {"16128-1", "13955-0"}
LOINC_HCV_RNA = {"11011-4", "20416-4", "38180-6"}
LOINC_BP = {"85354-9", "55284-4", "8480-6", "8462-4"}

# HCC risk: chronic hepatitis B and cirrhosis (ICD-10 / text). Verify locally.
HCC_RISK_ICD10 = ("B18.0", "B18.1", "K70.3", "K74.3", "K74.4", "K74.5", "K74.6")
HCC_RISK_TEXT = re.compile(r"chronic hepatitis b|hepatitis b, chronic|\bchb\b|cirrhosis|만성\s*b형\s*간염|간경변", re.I)

# Context for radiology decisions (Fleischner exclusions, ACR adrenal work-up)
# Malignancy: ICD-10 C00–C97 except C44 (non-melanoma skin), or personal history Z85
_MALIGNANCY_TEXT = re.compile(r"cancer|carcinoma|malignan\w*|lymphoma|leuk(?:a)?emia|myeloma|melanoma|sarcoma|암\b|암$", re.I)
_IMMUNO_ICD10 = ("B20", "B21", "B22", "B23", "B24", "D80", "D81", "D82", "D83", "D84", "Z94", "Z79.6")
_IMMUNO_TEXT = re.compile(r"\bhiv\b|transplant|immunodeficien\w*|immunosuppress\w*|이식|면역결핍", re.I)

# Smoking status (LOINC 72166-2) → current / former / never (SNOMED CT)
LOINC_SMOKING = {"72166-2"}
SMOKING_SNOMED = {
    "449868002": "current", "428041000124106": "current", "77176002": "current",
    "428071000124103": "current", "428061000124105": "current", "65568007": "current",
    "8517006": "former", "266919005": "never",
}

# Drugs whose start (or dose increase) makes monitoring labs due within 14 days (R010), and the labs
# that satisfy it: by normalised analyte (any specimen code a laboratory uses) or by LOINC code.
# (label, drug-name pattern, analytes, LOINC codes)
# Metformin is not here: renal function is checked before starting and then yearly, not after a start.
DRUG_MONITORING = [
    ("levothyroxine", r"levothyrox", {"tsh"}, {"3016-3"}),
    ("lithium", r"\blithium", set(), {"14334-7"}),
    # Renin-angiotensin blockers, MRAs and diuretics: potassium and creatinine (KDIGO 2012; NICE NG136)
    ("ace inhibitor", r"\b\w+pril\b", {"potassium", "creatinine"}, {"2823-3", "6298-4", "2160-0", "38483-4"}),
    ("angiotensin receptor blocker", r"\b\w+sartan\b|sacubitril", {"potassium", "creatinine"},
     {"2823-3", "6298-4", "2160-0", "38483-4"}),
    ("mineralocorticoid antagonist", r"spironolactone|eplerenone|finerenone", {"potassium", "creatinine"},
     {"2823-3", "6298-4", "2160-0", "38483-4"}),
    ("diuretic", r"furosemide|bumetanide|torsemide|hydrochlorothiazide|chlorthalidone|indapamide|metolazone",
     {"potassium", "sodium", "creatinine"}, {"2823-3", "6298-4", "2951-2", "2947-0", "2160-0", "38483-4"}),
    # Calcineurin inhibitors: drug level or renal function
    ("calcineurin inhibitor", r"tacrolimus|cyclosporin|ciclosporin", {"creatinine", "drug_level"}, {"2160-0", "38483-4"}),
    ("methotrexate", r"methotrexate", {"cbc", "liver", "creatinine"}, {"6690-2", "1742-6", "718-7"}),
    # Cytotoxic chemotherapy: blood count (and renal function) around the first cycle
    ("chemotherapy", r"paclitaxel|docetaxel|cisplatin|carboplatin|oxaliplatin|cyclophosphamide|doxorubicin|"
                     r"fluorouracil|capecitabine|gemcitabine|etoposide|irinotecan|vincristine",
     {"cbc", "creatinine"}, {"6690-2", "718-7", "26515-7", "2160-0", "38483-4"}),
]
DRUG_MONITORING_LOINC = {label: loincs for label, _, _, loincs in DRUG_MONITORING}
# When the monitoring lab is due, if not the rule's 14 days: TSH 6–8 weeks after a levothyroxine start
# (ATA 2014), a lithium level about a week after a start (NICE CG185)
MONITORING_DAYS = {"levothyroxine": 56.0, "lithium": 7.0}
ANTICOAGULANTS = {"warfarin", "coumadin", "와파린"}

# Thresholds (document local overrides with the lab director)
PSA_THRESHOLD_NG_ML = 4.0
HBA1C_UNCONTROLLED_PCT = 9.0

# Non-completion status normalisation. Completion is resource-specific below:
# arriving for a visit, for example, is not evidence that the visit occurred.
STATUS_MAP = {
    "preliminary": "pending", "registered": "pending",
    "partial": "pending",
    # appointments
    "arrived": "pending", "checked-in": "pending",
    "booked": "scheduled", "pending": "scheduled", "proposed": "scheduled",
    "waitlist": "scheduled", "noshow": "no_show",
    # requests / procedures / communications / encounters
    "active": "pending", "on-hold": "pending", "in-progress": "pending",
    "preparation": "planned",
}

COMPLETION_STATUSES = {
    "Observation": {"final", "amended", "corrected"},
    "DiagnosticReport": {"final", "amended", "corrected", "appended"},
    "Procedure": {"completed"}, "Communication": {"completed"},
    "Encounter": {"finished"}, "Appointment": {"fulfilled"},
    "ImagingStudy": {"available"}, "DocumentReference": {"current"},
    # A request documents an issued order, not that the requested care occurred.
    "ServiceRequest": {"completed"}, "MedicationRequest": {"active", "completed"},
}
REQUEST_EVENT_TYPES = {
    EventType.COLPOSCOPY_REFERRAL.value, EventType.BIOPSY_ORDER.value,
    EventType.SPECIALIST_REFERRAL.value, EventType.IMAGING_ORDER.value, EventType.LAB_ORDER.value,
}


# ── Small FHIR helpers ───────────────────────────────────────────────────────

def _codings(concept: Optional[Dict]) -> List[Dict]:
    return (concept or {}).get("coding", []) or []


def _concept_text(concept: Optional[Dict]) -> str:
    if not concept:
        return ""
    parts = [concept.get("text", "")] + [c.get("display", "") for c in _codings(concept)]
    return " ".join(dict.fromkeys(p for p in parts if p))      # text often repeats the display


def _codes(concept: Optional[Dict]) -> set:
    return {c.get("code") for c in _codings(concept) if c.get("code")}


def _codes_of_categories(resource: Dict) -> set:
    cats = resource.get("category", [])
    return set().union(*[_codes(c) for c in (cats if isinstance(cats, list) else [cats])]) if cats else set()


# HL7 v2-0074 diagnostic service sections (FHIR DiagnosticReport.category) and plain words
_IMAGING_CATEGORY = {"rad", "ct", "rx", "nmr", "nms", "rus", "vus", "ous", "cus", "xrc", "mri", "imaging", "radiology"}
_PATHOLOGY_CATEGORY = {"pat", "sp", "cp", "cg", "pathology", "cytology", "histology"}


def _all_category_text(resource: Dict) -> str:
    cats = resource.get("category", [])
    if isinstance(cats, dict):
        cats = [cats]
    return " ".join(_concept_text(c) + " " + " ".join(_codes(c)) for c in cats).lower()


# fullUrl → "Type/id" for the bundle being read (transaction bundles reference entries by urn:uuid)
_FULL_URLS: contextvars.ContextVar = contextvars.ContextVar("clinloop_full_urls", default={})


def _ref_id(reference: Optional[Dict], resource_type: str = "Patient") -> Optional[str]:
    ref = str((reference or {}).get("reference", "") or "")
    ref = _FULL_URLS.get().get(ref, ref)                     # "urn:uuid:…" → "Patient/123"
    prefix = f"{resource_type}/"
    if ref.startswith(prefix):
        return ref[len(prefix):].split("/_history/")[0]
    from .source_identity import absolute_identity
    absolute = absolute_identity(ref)
    if absolute and absolute[1].startswith(prefix):
        return absolute[1][len(prefix):].split('/_history/')[0]
    return None


def _patient_id(resource: Dict) -> Optional[str]:
    for key in ("subject", "patient", "for"):
        pid = _ref_id(resource.get(key))
        if pid:
            return pid
    for participant in resource.get("participant", []):     # Appointment
        pid = _ref_id(participant.get("actor"))
        if pid:
            return pid
    return None


def _first(*values):
    for v in values:
        if v:
            return v
    return None


def _explicit_event_type(resource: Dict) -> Optional[str]:
    for ext in resource.get("extension", []):
        if ext.get("url") == CLINLOOP_EVENT_TYPE_URL and ext.get("valueCode"):
            return ext["valueCode"]
    return None


def _status(resource: Dict) -> str:
    raw = str(resource.get("status") or "").strip().lower()
    rtype = resource.get("resourceType")
    if rtype in {"ServiceRequest", "MedicationRequest"} and raw in {"active", "completed"}:
        # FHIR intent distinguishes a proposal/plan from authorization to act.
        # Even a completed plan is not evidence that an order/referral was issued.
        if resource.get("intent") not in {"order", "original-order", "reflex-order", "filler-order", "instance-order"}:
            return "unknown"
    if rtype == "Condition":
        # Condition uses clinicalStatus, not a top-level status. It supplies context.
        known = {"active", "recurrence", "relapse", "remission", "resolved", "inactive"}
        return "completed" if _codes(resource.get("clinicalStatus")) & known else "unknown"
    if raw in COMPLETION_STATUSES.get(rtype, set()):
        return "completed"
    if rtype == "ServiceRequest" and raw == "active":
        return "ordered"
    return STATUS_MAP.get(raw, raw if raw in {"cancelled", "canceled", "entered-in-error", "not-done",
                                             "revoked", "stopped", "unknown", "draft"} else "unknown")


def _flag_from_interpretation(resource: Dict) -> Optional[str]:
    for interp in resource.get("interpretation", []):
        for code in _codes(interp):
            if code in INTERPRETATION_FLAGS:
                return INTERPRETATION_FLAGS[code]
    return None


def _flag_from_reference_range(resource: Dict, value: Any) -> Optional[str]:
    """
    HIGH or LOW from the result's own reference range, when the laboratory sent a range but no
    interpretation code (common in HL7 v2 feeds mapped to FHIR). Only the normal range is used
    (a range typed as therapeutic or for another population is not), and only when it is unambiguous.
    """
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    ranges = [rr for rr in resource.get("referenceRange", [])
              if not rr.get("appliesTo") and not rr.get("age")
              and (not rr.get("type") or _codes(rr.get("type")) & {"normal"})]
    if len(ranges) != 1:
        return None
    low = (ranges[0].get("low") or {}).get("value")
    high = (ranges[0].get("high") or {}).get("value")
    if isinstance(high, (int, float)) and value > high:
        return "HIGH"
    if isinstance(low, (int, float)) and value < low:
        return "LOW"
    return None


# ── Resource mappers ─────────────────────────────────────────────────────────

def _validate_measurement_quantities(resource: Dict) -> None:
    """Invalid stated measurements cannot establish clinical completion.

    This validates FHIR numeric representation, not physiological ranges or
    laboratory-specific units. Mapper failures remain aggregate review warnings.
    """
    components = resource.get("component", [])
    if not isinstance(components, list) or any(not isinstance(c, dict) for c in components):
        raise ValueError("Observation components are malformed")
    for item in [resource, *components]:
        if "valueQuantity" not in item:
            continue
        quantity = item["valueQuantity"]
        if not isinstance(quantity, dict):
            raise ValueError("Observation quantity is malformed")
        value = quantity.get("value")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError("Observation measurement is not a finite number")


def _map_observation(r: Dict) -> List[Tuple[str, str, Dict]]:
    """Returns [(event_type, timestamp, details)]."""
    ts = _first(r.get("effectiveDateTime"), (r.get("effectivePeriod") or {}).get("end"), r.get("issued"))
    code_text = _concept_text(r.get("code")).lower()
    codes = _codes(r.get("code"))

    # A model-based second reader's flag on a report (second_reader.py): opens R058, a review for a person
    tags = {t.get("code") for t in (r.get("meta") or {}).get("tag", []) if t.get("system") == CLINLOOP_TAG_SYSTEM}
    if "second-reader" in tags:
        from .second_reader import map_flag
        return map_flag(r, ts)

    # Imaging-AI output (approved product or ClinLoop's model runner): a second reader, not a lab result
    if _is_ai_observation(r):
        return _map_ai_observation(r, ts)

    # An electrocardiogram: AF becomes a diagnosis (R054), QTc ≥ 500 ms opens R059 (ecg.py)
    from .ecg import is_ecg, map_ecg
    if is_ecg(r):
        text = " ".join(filter(None, [str(r.get("valueString") or ""), _concept_text(r.get("valueCodeableConcept")),
                                      " ".join(str(n.get("text") or "") for n in r.get("note", []))]))
        return map_ecg(r, ts, text)

    # Smoking status is context for lung-nodule risk, not a lab result
    if codes & LOINC_SMOKING or "smoking status" in code_text or "tobacco smoking" in code_text:
        value_codes = _codes(r.get("valueCodeableConcept"))
        value_text = _concept_text(r.get("valueCodeableConcept")).lower()
        status = next((SMOKING_SNOMED[c] for c in value_codes if c in SMOKING_SNOMED), None)
        if status is None:
            status = ("never" if re.search(r"never|비흡연", value_text) else
                      "former" if re.search(r"former|ex-?smoker|과거", value_text) else
                      "current" if re.search(r"current|smoker|흡연", value_text) else None)
        if status is None:
            return []
        return [(EventType.RISK_FACTOR.value, ts, {"smoking": status, "mapping": [f"Observation(smoking status)→risk_factor: {status}"]})]

    _validate_measurement_quantities(r)

    # Vital signs are not lab results: a high BP reading must not raise
    # "abnormal lab" alerts. A recorded BP is evidence of a BP check.
    if "vital-signs" in _all_category_text(r) or codes & LOINC_BP or "blood pressure" in code_text:
        if codes & LOINC_BP or "blood pressure" in code_text or "혈압" in code_text:
            return [(EventType.BP_CHECK.value, ts, {"mapping": ["Observation(blood pressure)→bp_check"]})]
        return []
    details: Dict[str, Any] = {"test": _concept_text(r.get("code")) or None, "loinc": sorted(codes)}
    analyte = analyte_of(_concept_text(r.get("code")), sorted(codes))
    if analyte:
        details["analyte"] = analyte          # matches a note's "repeat potassium" plan (R048)

    value = None
    if "valueQuantity" in r:
        value = (r["valueQuantity"] or {}).get("value")
        details["value"] = value
        details["unit"] = (r["valueQuantity"] or {}).get("unit")
    value_text = _concept_text(r.get("valueCodeableConcept")) or str(r.get("valueString", ""))
    if value_text:
        details["result"] = value_text

    flag = _flag_from_interpretation(r) or _flag_from_reference_range(r, value)
    if flag:
        details["flag"] = flag
    rng = [rr for rr in r.get("referenceRange", []) if not rr.get("appliesTo")]
    if len(rng) == 1:
        for side in ("low", "high"):
            if isinstance((rng[0].get(side) or {}).get("value"), (int, float)):
                details[f"ref_{side}"] = rng[0][side]["value"]
    if r.get("issued") and r.get("effectiveDateTime"):
        details["collected"] = r["effectiveDateTime"]          # collection time; ts below is the result time
        details["issued"] = r["issued"]
    mapping = ["Observation→lab_result"]

    # HIV, hepatitis B and TB infection tests, read against their guidelines (guideline_reports, R060–R062)
    from .guideline_reports import classify_lab
    interp_codes = {c for i in r.get("interpretation", []) for c in _codes(i)}
    guideline = classify_lab(codes, code_text, value_text, flag, value, details.get("unit"), interp_codes)
    if guideline is not None:
        details.pop("flag", None)        # the guideline rule is the obligation; no generic "abnormal" duplicates
        mapping += guideline["mapping"]
        condition = guideline.get("condition")
        if condition:
            details["condition"] = condition
            details["evidence_span"] = value_text or (f"{value} {details.get('unit') or ''}".strip() if value is not None else None)
        if condition == "hiv_screen_reactive":
            details["followup_match"] = {"R060": {"specialty": ["infectious_disease"],
                                                  "_only_for": [EventType.SPECIALIST_REFERRAL.value,
                                                                EventType.REFERRAL_VISIT.value]}}
        elif condition == "hbsag_positive":
            details["followup_match"] = {"R061": {"specialty": ["hepatology", "gastroenterology", "infectious_disease"],
                                                  "_only_for": [EventType.SPECIALIST_REFERRAL.value,
                                                                EventType.REFERRAL_VISIT.value]}}
        elif condition == "tb_infection_test_positive":
            details["followup_regions"] = {"R062": ["chest", "lung"]}
        if guideline.get("review_note"):
            details["review_note_all"] = guideline["review_note"]
        details["mapping"] = mapping
        events = [(EventType.LAB_RESULT.value, ts, details)]
        if guideline.get("followup_event"):
            events.append((guideline["followup_event"], ts, {"test": details.get("test"),
                                                             "mapping": guideline["mapping"]}))
        return events

    is_culture = "culture" in code_text or "배양" in code_text or "microbiology" in _all_category_text(r)
    if is_culture:
        positive = flag in ("ABNORMAL", "CRITICAL") or bool(
            re.search(r"\b(growth|positive|isolated)\b", value_text, re.I)
            and not re.search(r"\bno growth\b", value_text, re.I))
        details["result"] = "positive" if positive else "negative"
        if "blood" in code_text:
            details["culture_type"] = "blood"
        return [(EventType.CULTURE_RESULT.value, ts, {**details, "mapping": ["Observation(culture)→culture_result"]})]

    if codes & LOINC_FIT or re.search(r"\b(fit|fecal immunochemical|immunochemical.*stool|분변잠혈)\b", code_text):
        details["test"] = "FIT"
        details.pop("analyte", None)
        positive = flag in ("ABNORMAL", "CRITICAL", "HIGH") or bool(
            re.search(r"\b(positive|detected|양성)\b", value_text, re.I)
            and not re.search(r"\bnot detected\b", value_text, re.I))
        details["result"] = "positive" if positive else "negative"
        # The colonoscopy rule (R017) is the obligation; a generic
        # "abnormal result" flag would add duplicate alerts for one finding.
        details.pop("flag", None)
        mapping.append("FIT code/text")
    elif codes & LOINC_INR:
        # INR is judged against the therapeutic target (2–3 on warfarin), not
        # the reference range, so only a critical value raises an alert.
        if flag != "CRITICAL":
            details.pop("flag", None)
        mapping.append("INR: reference-range flag ignored unless critical")
    elif codes & LOINC_HCV_AB or re.search(r"\b(hcv|hepatitis c)\b.*\b(ab|antibod\w*)\b", code_text):
        reactive = flag in ("ABNORMAL", "HIGH", "CRITICAL") or bool(
            re.search(r"\b(positive|reactive|detected|양성)\b", value_text, re.I)
            and not re.search(r"\b(non-?reactive|not detected)\b", value_text, re.I))
        details.pop("flag", None)   # R026 is the obligation; avoid generic duplicates
        if reactive:
            details["condition"] = "hcv_antibody_positive"
            mapping.append("HCV antibody reactive→hcv_antibody_positive")
    elif codes & LOINC_TSH and flag in ("HIGH", "LOW", "ABNORMAL", "CRITICAL"):
        details["condition"] = "abnormal_thyroid"
        details["followup_match"] = {"R012": {"analyte": "tsh"}}      # a repeat thyroid test, not any lab
        mapping.append("TSH out of range→abnormal_thyroid")
    elif codes & LOINC_HBA1C and isinstance(value, (int, float)) and value >= HBA1C_UNCONTROLLED_PCT:
        details["condition"] = "uncontrolled_hba1c"
        mapping.append(f"HbA1c ≥{HBA1C_UNCONTROLLED_PCT}%→uncontrolled_hba1c")
    elif codes & LOINC_PSA and isinstance(value, (int, float)) and value > PSA_THRESHOLD_NG_ML:
        details["condition"] = "elevated_psa"
        # Closed by a urology (or oncology) referral or a prostate biopsy, not by any referral or biopsy
        details["followup_match"] = {"R004": {"specialty": ["urology", "oncology"], "_lenient": True,
                                              "_only_for": [EventType.SPECIALIST_REFERRAL.value]}}
        details["followup_regions"] = {"R004": ["prostate"]}
        mapping.append(f"PSA >{PSA_THRESHOLD_NG_ML}→elevated_psa")
    elif re.search(r"cervical|pap\b|자궁경부", code_text):
        m = re.search(r"\b(HSIL|LSIL|ASC-H|ASC-US|AGC|AIS|squamous cell carcinoma)\b", value_text, re.I)
        if m:
            details["condition"] = "abnormal_cervical_cytology"
            details["evidence_span"] = value_text
            mapping.append(f"cytology '{m.group(1)}'→abnormal_cervical_cytology")

    details["mapping"] = mapping
    events = [(EventType.LAB_RESULT.value, ts, details)]

    # Results that themselves satisfy a pending obligation
    if codes & LOINC_HCV_RNA or re.search(r"\b(hcv|hepatitis c)\b.*\brna\b", code_text):
        events.append((EventType.HCV_RNA_TEST.value, ts, {"mapping": ["HCV RNA→hcv_rna_test"]}))
    if re.search(r"glucose tolerance|\bogtt\b|75\s*g|포도당\s*부하", code_text):
        events.append((EventType.POSTPARTUM_GLUCOSE_TEST.value, ts, {"mapping": ["OGTT→postpartum_glucose_test"]}))
    if codes & LOINC_HBA1C:
        events.append((EventType.HBA1C_RECHECK.value, ts, {"loinc": sorted(codes), "mapping": ["HbA1c→hba1c_recheck"]}))
    if codes & LOINC_INR:
        events.append((EventType.INR_RECHECK.value, ts, {"loinc": sorted(codes), "mapping": ["INR→inr_recheck"]}))
    return events


_MALIGNANT = re.compile(r"(adenocarcinoma|carcinoma|malignan\w*|high-grade dysplasia|melanoma|lymphoma|sarcoma|암|"
                        # High-grade cervical cytology/histology: colposcopy and treatment are due (ASCCP 2019)
                        r"\bHSIL\b|high[- ]grade squamous intraepithelial lesion|\bASC-H\b|\bAGC\b|"
                        r"atypical glandular cells|\bCIN\s*(?:2|3|II|III)\b|"
                        # High-risk breast lesions: surgical excision is usually advised
                        r"atypical (?:ductal|lobular) hyperplasia|\bADH\b|\bALH\b|lobular (?:carcinoma|neoplasia) in situ|\bLCIS\b|"
                        # Precancer of the endometrium: gynecologic oncology referral
                        r"atypical endometrial hyperplasia|endometrioid intraepithelial neoplasia|\bEIN\b)",
                        re.I)


_INDETERMINATE_MALIGNANCY = re.compile(
    r"((?:malignan\w*|carcinoma|malignant cells?|neoplasm)\s+(?:cannot|can ?not|could not)\s+be\s+(?:excluded|ruled out)"
    r"|cannot (?:exclude|rule out) (?:a )?(?:malignan\w*|carcinoma|neoplasm)"
    r"|suspicious for (?:malignan\w*|carcinoma|neoplasm|adenocarcinoma|lymphoma)"
    r"|atypical cells? (?:present|identified|seen)"
    # Thyroid cytology: Bethesda III (AUS), IV (follicular neoplasm), V (suspicious), VI (malignant) need action
    r"|bethesda\s*(?:system\s*)?(?:category\s*)?(?:III|IV|V|VI|3|4|5|6)\b|atypia of undetermined significance|\bAUS\b"
    r"|follicular neoplasm|follicular lesion of undetermined significance|\bFLUS\b"
    r"|악성\s*(?:을|를|의\s*가능성을?)?\s*배제(?:할\s*)?\s*수\s*없|악성\s*(?:이|으로)?\s*의심)", re.I)


def _map_diagnostic_report(r: Dict) -> List[Tuple[str, str, Dict]]:
    ts = _first(r.get("effectiveDateTime"), (r.get("effectivePeriod") or {}).get("end"), r.get("issued"))
    from .ecg import is_ecg, map_ecg
    if is_ecg(r) or "EC" in _codes_of_categories(r):        # HL7 diagnostic service section EC: electrocardiac
        return map_ecg(r, ts, " ".join(filter(None, [r.get("conclusion", "")] +
                                              [_concept_text(c) for c in r.get("conclusionCode", [])])))
    category = _all_category_text(r)
    code_text = _concept_text(r.get("code"))
    conclusion = " ".join(filter(None, [r.get("conclusion", ""),
                                        " ".join(_concept_text(c) for c in r.get("conclusionCode", []))]))
    details: Dict[str, Any] = {"report": code_text or None, "conclusion": conclusion or None}
    studies = [norm_ref(s.get("reference")) for s in r.get("imagingStudy", []) if s.get("reference")]
    if studies:
        details["imaging_studies"] = studies
    tags = {t.get("code") for t in (r.get("meta") or {}).get("tag", []) if t.get("system") == CLINLOOP_TAG_SYSTEM}
    if "outside-report" in tags:
        confidence = next((x.get("valueDecimal") for x in r.get("extension", []) if x.get("url") == OCR_CONFIDENCE_URL), None)
        method = "OCR" if "ocr" in tags else "PDF text"
        details["outside_report"] = {"method": method, "confidence": confidence,
                                     "confirmed": "human-confirmed" in tags}
    if "outside-report" in tags and "human-confirmed" not in tags:
        details["review_note_all"] = (
            f"Read from an outside report ({method}"
            + (f", recognition confidence {confidence:.0f}%" if isinstance(confidence, (int, float)) else "")
            + "): check the text and the date against the original document."
            + (" The report date was not found; the upload date was used." if "date-unknown" in tags else ""))

    from .guideline_reports import (colonoscopy_interval, echo_findings, is_colon_pathology,
                                    is_colonoscopy_report, is_echo_report)
    if is_echo_report(code_text, category):
        return _map_echo_report(ts, conclusion, details)
    # Whole codes and words, not fragments: "Hepatology" and "Outpatient" contain "pat"
    tokens = set(re.findall(r"[a-z]+", category))
    is_imaging = bool(tokens & _IMAGING_CATEGORY) or "radiolog" in category or "imaging" in category
    is_pathology = bool(tokens & _PATHOLOGY_CATEGORY) or "patholog" in category
    if not is_pathology and is_colonoscopy_report(code_text, category, conclusion):
        events = [(EventType.COLONOSCOPY.value, ts, {**details, "mapping": ["DiagnosticReport(colonoscopy)→colonoscopy"]})]
        finding = _colonoscopy_finding(ts, colonoscopy_interval(conclusion), details, "colonoscopy report")
        return events + finding

    if is_imaging:
        return map_radiology_report(ts, code_text, conclusion, details)

    if is_pathology:
        mapping = ["DiagnosticReport(PAT)→pathology_result"]
        # Read the diagnosis, not the clinical history ("r/o melanoma vs SK" is the question, not the answer)
        dx = re.search(r"(?:^|\n)\s*(?:final\s+)?(?:pathologic(?:al)?\s+)?diagnos[ie]s\s*[:：]|(?:^|\n)\s*(?:병리\s*)?진단\s*[:：]",
                       conclusion, re.I)
        diagnosis = conclusion[dx.end():] if dx else conclusion
        m = _first_affirmed(_MALIGNANT, diagnosis)
        if not m:
            # "Atypical cells present; malignancy cannot be excluded", "suspicious for carcinoma": not a
            # diagnosis of cancer, but not a benign result either. It needs the same notification and work-up
            m = _INDETERMINATE_MALIGNANCY.search(diagnosis)
            if m and re.search(r"\b(?:no|not|negative)\b[^.;\n]{0,15}$", diagnosis[max(0, m.start() - 20):m.start()], re.I):
                m = None
        if m:
            details.update(condition="abnormal", evidence_span=_span(conclusion, m))
            mapping.append(f"'{m.group(1)}'→abnormal")
        details["mapping"] = mapping
        events = [(EventType.PATHOLOGY_RESULT.value, ts, details)]
        from .guideline_reports import _CANCER, _affirmed
        sites = biopsy_regions(conclusion)
        # Cancer itself (adenocarcinoma, carcinoma), not high-grade dysplasia, which stays on surveillance
        if _affirmed(_CANCER, conclusion) and (not sites or "colon" in sites):
            details["colon_cancer"] = True      # a colonoscopy with cancer follows the cancer pathway (R063 not opened)
        if is_colon_pathology(conclusion):     # polyp histology sets the surveillance interval (R063)
            base = {k: v for k, v in details.items() if k not in ("condition", "evidence_span", "mapping")}
            interval = colonoscopy_interval(conclusion)
            if interval.get("cancer"):
                details["colon_cancer"] = True      # this colonoscopy follows the cancer pathway, not surveillance
            events += _colonoscopy_finding(ts, interval, base, "polyp pathology")
        return events

    return []  # lab DiagnosticReports: the referenced Observations carry the data


def _colonoscopy_finding(ts, interval: Dict[str, Any], details: Dict[str, Any], source: str) -> List[Tuple[str, str, Dict]]:
    """A colonoscopy finding that sets a surveillance interval of 3 years or less (R063), or nothing."""
    if not interval.get("days"):
        return []
    out = {**details, "condition": "colonoscopy_surveillance", "source": source,
           "rule_deadline_days": {"R063": interval["days"]},
           # A colonoscopy within 30 days (completion, re-resection) is not the surveillance examination
           "followup_not_before_days": {"R063": 30},
           "evidence_span": "; ".join(interval["reasons"]),
           "mapping": [f"DiagnosticReport({source})→colonoscopy_finding"] + interval["reasons"]}
    if interval.get("review_note"):
        out["review_note_all"] = interval["review_note"]
    return [(EventType.COLONOSCOPY_FINDING.value, ts, out)]


def _map_echo_report(ts, text: str, details: Dict[str, Any]) -> List[Tuple[str, str, Dict]]:
    """An echocardiogram: the study itself (closes R016), severe aortic stenosis (R064), reduced EF (R065)."""
    from .guideline_reports import echo_findings
    f = echo_findings(text or "")
    mapping = ["DiagnosticReport(echo)→echocardiogram"]
    extra: List[str] = []
    out = {**details, "lvef": f["lvef"]}
    if f["severe_as"]:
        extra.append("severe_aortic_stenosis")
        mapping.append("severe aortic stenosis: " + "; ".join(f["as_evidence"]))
        out["followup_match"] = {"R064": {"specialty": ["cardiology", "cardiac_surgery"]}}
    elif f["as_evidence"]:
        mapping += f["as_evidence"]
    if f["reduced_ef"]:
        extra.append("reduced_ejection_fraction")
        mapping.append(f["ef_evidence"])
        out.setdefault("followup_match", {})["R065"] = {"specialty": ["cardiology"]}
    if extra:
        out["extra_conditions"] = extra
        out["evidence_span"] = "; ".join(filter(None, f["as_evidence"] + [f["ef_evidence"] or ""]))
    out["mapping"] = mapping
    return [(EventType.ECHOCARDIOGRAM.value, ts, out)]


def _is_ai_observation(r: Dict) -> bool:
    tags = {t.get("code") for t in (r.get("meta") or {}).get("tag", []) if t.get("system") == CLINLOOP_TAG_SYSTEM}
    if "imaging-ai" in tags:
        return True
    return bool(r.get("device")) and "imaging" in _all_category_text(r)


def _ai_threshold(key: Optional[str]) -> float:
    """Per-finding operating point: CLINLOOP_AI_THRESHOLD_<KEY>, else CLINLOOP_AI_THRESHOLD, else 0.5."""
    for name in (f"CLINLOOP_AI_THRESHOLD_{(key or '').upper()}", "CLINLOOP_AI_THRESHOLD"):
        try:
            return float(os.environ[name])
        except (KeyError, ValueError):
            continue
    return DEFAULT_AI_THRESHOLD


def _map_ai_observation(r: Dict, ts: Optional[str]) -> List[Tuple[str, str, Dict]]:
    label = _concept_text(r.get("code"))
    product = (r.get("device") or {}).get("display") or "imaging AI"
    regulatory = next((x.get("valueString") for x in r.get("extension", []) if x.get("url") == REGULATORY_URL), "")
    body = _concept_text(r.get("bodySite"))
    regions = dicom_regions("", body) if body else []
    key = ai_finding_key(label, regions)
    score = (r.get("valueQuantity") or {}).get("value")
    try:
        score = float(score) if score is not None else None
    except (TypeError, ValueError):
        score = None
    if score is not None and (r.get("valueQuantity") or {}).get("unit") in ("%", "percent"):
        score = score / 100.0
    interp = _flag_from_interpretation(r)
    codes = {c for i in r.get("interpretation", []) for c in _codes(i)}
    if codes & {"POS", "A", "AA", "H", "DET"} or interp in ("ABNORMAL", "HIGH", "CRITICAL"):
        positive, basis = True, "vendor flagged positive"
    elif codes & {"NEG", "N", "ND"}:
        positive, basis = False, "vendor flagged negative"
    elif score is not None and score > 1:
        positive, basis = False, f"score {score:g} on an unknown scale: set a vendor flag or label map"
    elif score is not None:
        positive, basis = score >= _ai_threshold(key), f"score {score:g} vs threshold {_ai_threshold(key):g}"
    else:
        positive, basis = False, "no score or flag"
    links = r.get("derivedFrom", [])
    study_ref = next((norm_ref(x.get("reference")) for x in links if "ImagingStudy" in str(x.get("reference"))), None)
    study_uid = next((study_uid_from((x.get("identifier") or {}).get("value")) for x in links
                      if "dicom" in str((x.get("identifier") or {}).get("system", "")).lower()
                      or str((x.get("identifier") or {}).get("value", "")).startswith("urn:oid:")), None)
    details = {"finding_label": label, "finding_key": key, "score": score, "positive": positive,
               "product": product, "regulatory": regulatory or "not stated",
               "research_use": regulatory_unverified(regulatory), "study_ref": study_ref, "study_uid": study_uid,
               "study_time": ts,
               "regions": regions,
               "mapping": [f"Observation(imaging AI: {product})→ai_finding '{label}'"
                           f"{' → ' + key if key else ' (label not mapped)'}: {'positive' if positive else 'negative'} ({basis})"]}
    return [(EventType.AI_FINDING.value, ts, details)]


def _map_imaging_study(r: Dict) -> List[Tuple[str, str, Dict]]:
    """ImagingStudy (from the PACS or a FHIR server): the study was performed, of this modality and body region."""
    ts = r.get("started")
    modalities = {c for m in r.get("modality", []) for c in [m.get("code")] if c}
    modalities |= {(s.get("modality") or {}).get("code") for s in r.get("series", []) if (s.get("modality") or {}).get("code")}
    body = [_concept_text(s.get("bodySite")) or (s.get("bodySite") or {}).get("display") or "" for s in r.get("series", [])]
    descriptions = [r.get("description") or ""] + [s.get("description") or "" for s in r.get("series", [])] \
        + [_concept_text(c) for c in r.get("procedureCode", [])]
    regions = sorted(set().union(*[set(dicom_regions(b, *descriptions)) for b in (body or [""])]))
    details = {"study": " / ".join(filter(None, descriptions)) or None, "modalities": sorted(modalities),
               "body_regions": regions,
               "study_uid": study_uid_from(next((i.get("value") for i in r.get("identifier", [])
                                                 if "dicom" in str(i.get("system"))), None)),
               "study_ref": f"ImagingStudy/{r.get('id')}",
               "mapping": [f"ImagingStudy({', '.join(sorted(modalities)) or '?'})"
                           f" [{', '.join(regions) or 'region unknown'}]"]}
    events: List[Tuple[str, str, Dict]] = []
    etype_for = {"ct": EventType.IMAGING_CT, "mri": EventType.IMAGING_MRI, "ultrasound": EventType.IMAGING_ULTRASOUND,
                 "xray": EventType.IMAGING_XRAY, "pet": EventType.IMAGING_PET, "mammography": EventType.IMAGING_XRAY}
    if "MG" in {m.upper() for m in modalities} and "breast" not in regions:
        regions = sorted(set(regions) | {"breast"})       # a mammogram is breast imaging whatever the body part says
        details["body_regions"] = regions
    for m in sorted(modalities):
        kind = DICOM_MODALITY.get(m.upper())
        if kind in etype_for:
            etype = etype_for[kind].value
            events.append((etype, ts, {**details, "mapping": details["mapping"] + [f"→{etype}"]}))
            if kind in ("ct", "pet") and "chest" in regions:
                events.append((EventType.FOLLOWUP_CT.value, ts, {**details, "mapping": details["mapping"] + ["chest CT→followup_ct"]}))
            if kind == "ultrasound" and re.search(r"echo|cardiac|heart|\btte\b|\btee\b|심장|심초음파",
                                                  " ".join(descriptions + body), re.I):
                events.append((EventType.ECHOCARDIOGRAM.value, ts, {**details, "mapping": details["mapping"] + ["→echocardiogram"]}))
            if kind in ("ct", "mri", "ultrasound") and ("liver" in regions or _LIVER.search(" ".join(descriptions))):
                events.append((EventType.LIVER_IMAGING.value, ts, {**details, "mapping": details["mapping"] + ["→liver_imaging"]}))
    return events


def _map_service_request(r: Dict) -> List[Tuple[str, str, Dict]]:
    ts = _first(r.get("authoredOn"), (r.get("occurrencePeriod") or {}).get("start"))
    text = (_concept_text(r.get("code")) + " " + _all_category_text(r)).lower()
    details = {"order": _concept_text(r.get("code")) or None}
    if "colposcopy" in text or "질확대경" in text:
        etype = EventType.COLPOSCOPY_REFERRAL.value
    elif ("biopsy" in text or "aspiration" in text or re.search(r"\bfna\b", text)
          or "조직검사" in text or "세침" in text):
        etype = EventType.BIOPSY_ORDER.value
        if _EUS.search(text):
            details["requested_procedure"] = EventType.ENDOSCOPIC_ULTRASOUND.value
    elif _EUS.search(text):
        etype = EventType.IMAGING_ORDER.value
        details["requested_procedure"] = EventType.ENDOSCOPIC_ULTRASOUND.value
    elif "referral" in text or "3457005" in text or "consult" in text or "의뢰" in text or "협진" in text:
        etype = EventType.SPECIALIST_REFERRAL.value
    elif "imaging" in text or "363679005" in text or re.search(r"\b(ct|mri|x-ray|ultrasound)\b", text):
        etype = EventType.IMAGING_ORDER.value
    else:
        etype = EventType.LAB_ORDER.value
    if etype == EventType.BIOPSY_ORDER.value:
        sites = biopsy_regions(_concept_text(r.get("code")) + " " + " ".join(_concept_text(b) for b in r.get("bodySite", [])))
        if sites:
            details["body_regions"] = sites
    if etype == EventType.SPECIALIST_REFERRAL.value:
        spec = specialty_of(_concept_text(r.get("code")) + " " + " ".join(
            _concept_text(c) for c in r.get("performerType", []) if isinstance(r.get("performerType"), list))
            + " " + _concept_text(r.get("performerType") if isinstance(r.get("performerType"), dict) else None))
        if spec:
            details["specialty"] = spec
            details["followup_match"] = {"R008": {"specialty": spec, "_lenient": True}}
    details["mapping"] = [f"ServiceRequest→{etype}"]
    return [(etype, ts, details)]


def _map_appointment(r: Dict) -> List[Tuple[str, str, Dict]]:
    ts = r.get("start")
    text = (_concept_text(r.get("appointmentType")) + " "
            + " ".join(_concept_text(s) for s in r.get("serviceType", [])) + " "
            + " ".join(_concept_text(s) for s in r.get("specialty", [])) + " "
            + str(r.get("description", ""))).lower()
    if "colposcopy" in text or "질확대경" in text:
        return [(EventType.COLPOSCOPY_VISIT.value, ts, {"mapping": ["Appointment(colposcopy)→colposcopy_visit"]})]
    if _CHEST_CT.search(text):
        return [(EventType.FOLLOWUP_CT.value, ts, {"body_regions": ["chest", "lung"],
                                                    "mapping": ["Appointment(chest CT)→followup_ct"]})]
    if "colonoscopy" in text or "대장내시경" in text:
        return [(EventType.COLONOSCOPY.value, ts, {"mapping": ["Appointment(colonoscopy)→colonoscopy"]})]
    if _PSYCH.search(text):
        return [(EventType.MENTAL_HEALTH_FOLLOWUP.value, ts, {"mapping": ["Appointment(mental health)→mental_health_followup"]}),
                (EventType.FOLLOWUP_APPOINTMENT.value, ts, {"mapping": ["Appointment→followup_appointment"]})]
    if "blood pressure" in text or "혈압" in text:
        return [(EventType.BP_CHECK.value, ts, {"mapping": ["Appointment(BP check)→bp_check"]})]
    spec = specialty_of(text)
    extra = {"specialty": spec} if spec else {}
    events = [(EventType.FOLLOWUP_APPOINTMENT.value, ts, {**extra, "mapping": ["Appointment→followup_appointment"]})]
    if any(_ref_id(b, "ServiceRequest") for b in r.get("basedOn", [])):
        events.append((EventType.REFERRAL_VISIT.value, ts, {**extra, "mapping": ["Appointment.basedOn referral→referral_visit"]}))
    return events


def _map_communication(r: Dict) -> List[Tuple[str, str, Dict]]:
    ts = _first(r.get("sent"), r.get("received"))
    recipients = [x.get("reference", "") for x in r.get("recipient", [])]
    text = (_all_category_text(r) + " " + _concept_text(r.get("topic")) + " "
            + " ".join(_concept_text(c) for c in r.get("reasonCode", []))).lower()
    if "critical" in text or "panic" in text:
        etype = EventType.CRITICAL_VALUE_NOTIFICATION.value
    elif any(ref.startswith("Patient/") or ref.startswith("RelatedPerson/") for ref in recipients):
        etype = EventType.PATIENT_NOTIFICATION.value
    elif "callback" in text:
        etype = EventType.CALLBACK.value
    else:
        etype = EventType.PROVIDER_REVIEW.value
    medium = [_concept_text(m) for m in r.get("medium", [])]
    return [(etype, ts, {"method": ", ".join(medium) or None, "mapping": [f"Communication→{etype}"]})]


_EUS = re.compile(r"endoscopic ultrasound|\beus\b|내시경\s*초음파", re.I)
_PSYCH = re.compile(r"psychiatr|mental health|behavioral health|정신", re.I)


_OBSTETRIC = re.compile(r"obstetric|deliver|labou?r and|childbirth|caesarean|cesarean|분만|출산", re.I)
_HDP = re.compile(r"pre-?eclampsia|eclampsia|hellp|gestational hypertension|pregnancy[- ]induced hypertension|"
                  r"hypertensive disorder of pregnancy|임신\s*중독|자간전증|자간증|임신성\s*고혈압", re.I)
_HDP_SEVERE = re.compile(r"(?<![-\w])eclampsia|hellp|severe pre-?eclampsia|(?<!전)자간증", re.I)


def _map_encounter(r: Dict) -> List[Tuple[str, str, Dict]]:
    period = r.get("period") or {}
    enc_class = str((r.get("class") or {}).get("code", "")).upper()
    # Discharge diagnosis: reasonCode, or the display of the first diagnosis reference
    dx_text = " ".join(_concept_text(c) for c in r.get("reasonCode", []))
    if not dx_text:
        dx_text = " ".join((d.get("condition") or {}).get("display", "") for d in r.get("diagnosis", []))
    primary_dx = re.sub(r"[^a-z0-9]+", "_", dx_text.lower()).strip("_")
    service = " ".join([_concept_text(r.get("serviceType"))]
                       + [_concept_text(t) for t in r.get("type", [])]).lower()
    if enc_class in ("IMP", "ACUTE", "NONAC", "EMER", "OBSENC") and period.get("end") and _status(r) == "completed":
        details = {"primary_diagnosis": primary_dx, "encounter_class": enc_class,
                   "arrived_at": period.get("start"),
                   "mapping": [f"Encounter({enc_class}) end→discharge"]}
        if _OBSTETRIC.search(service + " " + dx_text):
            details["obstetric"] = True
        if enc_class in ("IMP", "ACUTE") and _PSYCH.search(service):
            details["psychiatric_admission"] = True
        if "severe" in primary_dx and re.search(r"preeclampsia|eclampsia|hypertens", primary_dx):
            details["severe_hypertension"] = True
        if period.get("start"):
            # An echocardiogram done during the stay answers a new heart-failure diagnosis (R016)
            details["followup_since"] = {"R016": period["start"]}
        return [(EventType.DISCHARGE.value, period["end"], details)]
    if enc_class == "AMB" and str(r.get("status", "")).lower() == "finished" \
            and not re.search(r"death certific|사망\s*진단", service):      # paperwork after a death is not a visit
        when = _first(period.get("start"), period.get("end"))
        spec = specialty_of(service + " " + " ".join(_concept_text(s) for s in r.get("specialty", [])
                                                      if isinstance(r.get("specialty"), list)))
        extra = {"specialty": spec} if spec else {}
        events = [(EventType.FOLLOWUP_APPOINTMENT.value, when,
                   {**extra, "period_end": period.get("end"),
                    "mapping": ["Encounter(AMB) finished→followup_appointment"]})]
        if spec or any(_ref_id(b, "ServiceRequest") for b in r.get("basedOn", [])):
            # A visit in a named specialty, or one booked against a referral, completes a referral (R008)
            events.append((EventType.REFERRAL_VISIT.value, when,
                           {**extra, "mapping": ["Encounter(AMB, specialty or referral)→referral_visit"]}))
        if _PSYCH.search(service):
            events.append((EventType.MENTAL_HEALTH_FOLLOWUP.value, when,
                           {"mapping": ["Encounter(AMB, mental health)→mental_health_followup"]}))
        return events
    return []


# Diagnoses the rules depend on, recognised from ICD-10 / ICD-9 codes when a feed sends a code without
# its name (common in claims-derived and OMOP data). Codes are compared without dots.
_ICD_LABELS = [
    (("I5022", "I5023", "I5032", "I5033", "I5042", "I5043", "42822", "42823", "42832", "42833", "42842", "42843"),
     "chronic heart failure"),
    (("I50", "428"), "heart failure"),
    (("I48", "42731", "42732"), "atrial fibrillation"),
    (("I21", "I22", "410"), "myocardial infarction"),
    (("N186", "Z992", "Z49", "5856", "V451", "V56"), "end-stage renal disease on dialysis"),
    (("O14", "O15", "6424", "6425", "6426", "6427"), "pre-eclampsia"),
    (("O11", "O13", "O16", "6423"), "gestational hypertension"),
    (("K703", "K746", "5712", "5715", "5716"), "cirrhosis"),
    (("B180", "B181", "0702", "0703", "V0261"), "chronic hepatitis B"),
]


def icd_label(codes: Iterable[str]) -> str:
    """Plain names for the rule-relevant diagnoses among these ICD codes ('' if none)."""
    flat = [str(c).replace(".", "").upper() for c in codes]
    labels: List[str] = []
    for prefixes, label in _ICD_LABELS:
        if any(c.startswith(prefixes) for c in flat) and not any(label in x for x in labels):
            labels.append(label)          # "chronic heart failure" already says "heart failure"
    return "; ".join(labels)


def _map_condition(r: Dict) -> List[Tuple[str, str, Dict]]:
    """Active problem-list entries: all as context; HCC risk carries an obligation, cancer and immunocompromise inform radiology."""
    clinical = _codes(r.get("clinicalStatus")) or {"active"}
    if not clinical & {"active", "recurrence", "relapse"}:
        # A resolved hypertensive disorder of pregnancy is still the history the postpartum check needs (R024)
        text = " ".join(filter(None, [_concept_text(r.get("code")), icd_label(_codes(r.get("code")))]))
        if _HDP.search(text) and _codes(r.get("verificationStatus")) & {"refuted", "entered-in-error"} == set():
            ts = _first(r.get("onsetDateTime"), r.get("recordedDate"))
            return [(EventType.DIAGNOSIS.value, ts, {"diagnosis": text, "resolved": True,
                                                     "mapping": ["Condition(resolved HDP)→diagnosis, pregnancy history"]})]
        return []
    verification = next(iter(_codes(r.get("verificationStatus"))), None)
    if verification in ("refuted", "entered-in-error"):
        return []
    codes = _codes(r.get("code"))
    text = _concept_text(r.get("code"))
    label = icd_label(codes)
    if label and label.lower() not in text.lower():
        text = f"{text} ({label})" if text else label
    details: Dict[str, Any] = {"diagnosis": text, "codes": sorted(codes)}
    if verification:
        details["verification"] = verification
    mapping: List[str] = []
    if any(c.startswith(HCC_RISK_ICD10) for c in codes) or HCC_RISK_TEXT.search(text):
        details["hcc_risk"] = True
        mapping.append("Condition(HBV/cirrhosis)→diagnosis, hcc_risk")
    malignant = any(re.match(r"^C(?:[0-8]\d|9[0-7])", c) and not c.startswith("C44") for c in codes) \
        or any(c.startswith("Z85") for c in codes) or bool(_MALIGNANCY_TEXT.search(text))
    if malignant:
        details["malignancy"] = True
        mapping.append("Condition(malignancy)→diagnosis, context for radiology decisions")
    if any(c.startswith(("N18.6", "N186", "Z99.2", "Z992", "Z49")) for c in codes) or _DIALYSIS.search(text):
        details["renal_replacement"] = True
        mapping.append("Condition(end-stage kidney disease / dialysis)→diagnosis, no AKI warnings")
    if any(c.startswith(_IMMUNO_ICD10) for c in codes) or _IMMUNO_TEXT.search(text):
        details["immunocompromised"] = True
        mapping.append("Condition(immunocompromise)→diagnosis, context for radiology decisions")
    if not mapping:      # every active diagnosis is context (patient graph); only the flags above carry obligations
        mapping.append("Condition→diagnosis (context, no obligation of its own)")
    details["mapping"] = mapping
    ts = _first(r.get("onsetDateTime"), r.get("recordedDate"))
    return [(EventType.DIAGNOSIS.value, ts, details)]


def _drug_name(r: Dict) -> str:
    concept = r.get("medicationCodeableConcept")
    return _concept_text(concept).lower()


def _dose_text(r: Dict) -> str:
    """The prescribed dose (instruction text and quantities), to tell a dose change from a renewal."""
    parts = []
    for di in r.get("dosageInstruction", []):
        parts.append(str(di.get("text") or ""))
        for dr in di.get("doseAndRate", []):
            q = dr.get("doseQuantity") or {}
            if q.get("value") is not None:
                parts.append(f"{q.get('value')} {q.get('unit') or q.get('code') or ''}".strip())
    return " ".join(p for p in parts if p).strip().lower()


def _map_medication_request(r: Dict) -> List[Tuple[str, str, Dict]]:
    ts = r.get("authoredOn")
    name = _drug_name(r)
    details: Dict[str, Any] = {"medication": name or None}
    dose = _dose_text(r)
    if dose:
        details["dose"] = dose
    if ANTICOAGULANT_NAMES.search(name or ""):
        details["anticoagulant"] = True       # closes R054 (AF anticoagulation decision)
    if any(a in name for a in ANTICOAGULANTS):
        details.update(drug="warfarin", condition="anticoagulant_dose_change")
    else:
        for drug, pattern, _, _ in DRUG_MONITORING:
            if re.search(pattern, name or "", re.I):
                details.update(drug=drug, condition="requires_monitoring")
                details["followup_match"] = {"R010": {"drug": drug}}   # the lab that monitors this drug
                if drug in MONITORING_DAYS:
                    details["rule_deadline_days"] = {"R010": MONITORING_DAYS[drug]}
                break
    details["mapping"] = [f"MedicationRequest→medication_change ({details.get('condition', 'no rule')})"]
    return [(EventType.MEDICATION_CHANGE.value, ts, details)]


_LUNG_SITE = re.compile(r"\blung|pulmonary|\blobe\b|\b(?:RUL|RML|RLL|LUL|LLL)\b|lingula|bronch\w*|transthoracic|"
                        r"\bEBUS\b|폐|[우좌][상중하]엽|기관지", re.I)


_OTHER_BIOPSY_SITES = [(site, re.compile(rx, re.I)) for site, rx in (
    ("colon", r"\bcolon|colonic|rect(?:um|al)|sigmoid|대장|직장"), ("stomach", r"stomach|gastric|위\s*조직|위내시경"),
    ("esophagus", r"esophag\w*|oesophag\w*|식도"), ("skin", r"\bskin\b|punch|피부"),
    ("cervix", r"cervi(?:x|cal)|자궁경부"), ("uterus", r"endometri\w*|자궁내막"), ("prostate", r"prostat\w*|전립선"))]


def biopsy_regions(text: str) -> List[str]:
    """Where tissue was (or will be) sampled, from the procedure wording; [] when it does not say."""
    from .radiology import expand_regions, regions_in
    found = set(regions_in(text or ""))
    if _LUNG_SITE.search(text or ""):
        found |= {"lung", "chest"}
    for site, rx in _OTHER_BIOPSY_SITES:
        if rx.search(text or ""):
            found.add(site)
    return expand_regions(found) if found else []


_DIALYSIS = re.compile(r"dialysis|haemodialysis|hemodialysis|haemofiltration|hemofiltration|end[- ]stage (?:renal|kidney)|"
                       r"\bESRD\b|\bESKD\b|투석|말기\s*신부전", re.I)


def _map_procedure(r: Dict) -> List[Tuple[str, str, Dict]]:
    ts = _first(r.get("performedDateTime"), (r.get("performedPeriod") or {}).get("end"))
    text = _concept_text(r.get("code")).lower()
    # T14 lexical recognition only. Subtypes are retained, never equated for
    # target coverage; the active R018 closure barrier remains authoritative.
    from .breast_semantics import concept_action, completion_veto, breast_procedure_scope, procedure_notes_veto
    from .report_text import NormalizedView
    anatomy = NormalizedView(text + " " + " ".join(_concept_text(b) for b in r.get("bodySite", []))).text
    if breast_procedure_scope(r):
        action, state = concept_action(r.get("code"))
        if state != 'known' or action == 'specialist_review' or completion_veto(text) or procedure_notes_veto(r):
            return []
        return [(EventType.BREAST_BIOPSY.value, ts, {
            "procedure": _concept_text(r.get("code")), "sampling_action": action,
            "body_regions": biopsy_regions(anatomy),
            "mapping": ["Procedure(bounded EN/KO breast sampling; method retained)→breast_biopsy"],
            "semantic_profile": "breast-semantics-draft.v1"})]
    if "colonoscopy" in text or "대장내시경" in text:
        etype = EventType.COLONOSCOPY.value
    elif _EUS.search(text):
        etype = EventType.ENDOSCOPIC_ULTRASOUND.value
    elif "breast" in text and "biopsy" in text:
        etype = EventType.BREAST_BIOPSY.value
    elif "echocardiogra" in text or "심초음파" in text or re.search(r"\b(?:transthoracic|transesophageal) echo\b|\btte\b|\btee\b", text):
        etype = EventType.ECHOCARDIOGRAM.value
    elif "colposcopy" in text:
        etype = EventType.COLPOSCOPY_VISIT.value
    elif "biopsy" in text or "aspiration" in text or re.search(r"\bfna\b", text) or "조직검사" in text or "세침" in text:
        etype = EventType.BIOPSY_RESULT.value
    elif re.search(r"x-?ray|radiograph|\bcxr\b|chest film|흉부\s*(?:x|엑스|촬영)|\bct\b|computed tomograph|단층\s*촬영", text):
        from .radiology import expand_regions, regions_in
        regions = sorted(expand_regions(set(regions_in(text)) | ({"chest", "lung"} if re.search(r"\bcxr\b|chest|흉부|폐", text) else set())))
        is_ct = bool(re.search(r"\bct\b|computed tomograph|단층", text))
        etype = (EventType.IMAGING_CT if is_ct else EventType.IMAGING_XRAY).value
        out = [(etype, ts, {"procedure": _concept_text(r.get("code")), "body_regions": regions,
                            "mapping": [f"Procedure({'CT' if is_ct else 'radiograph'})→{etype}"]})]
        if is_ct and "chest" in regions:
            out.append((EventType.FOLLOWUP_CT.value, ts, {"body_regions": regions, "mapping": ["Procedure(chest CT)→followup_ct"]}))
        return out
    elif re.search(r"\breferral (?:to|for)\b|\breferred to\b|의뢰", text):
        # Some EHRs record a referral as a procedure ("Referral to cardiology service", SNOMED 3457005).
        # Only a referral to a recognised medical specialty counts: a dental or home-care referral
        # must not close a work-up (R004, R018 …).
        spec = specialty_of(_concept_text(r.get("code")))
        if not spec:
            return []
        when = _first(ts, r.get("performedDateTime"), (r.get("performedPeriod") or {}).get("start"))
        return [(EventType.SPECIALIST_REFERRAL.value, when,
                 {"order": _concept_text(r.get("code")), "specialty": spec,
                  "followup_match": {"R008": {"specialty": spec, "_lenient": True}},
                  "mapping": [f"Procedure(referral to {spec})→specialist_referral"]})]
    elif _DIALYSIS.search(text):
        # Context, not an obligation: creatinine on dialysis is not an AKI warning (R053)
        return [(EventType.DIAGNOSIS.value, ts, {"diagnosis": _concept_text(r.get("code")), "renal_replacement": True,
                                                 "dialysis_session": True,
                                                 "mapping": ["Procedure(dialysis)→diagnosis context: on renal replacement"]})]
    else:
        return []
    details = {"procedure": _concept_text(r.get("code")), "mapping": [f"Procedure→{etype}"]}
    if etype in (EventType.BIOPSY_RESULT.value, EventType.BREAST_BIOPSY.value):
        sites = biopsy_regions(_concept_text(r.get("code")) + " " + " ".join(_concept_text(b) for b in r.get("bodySite", [])))
        if sites:
            details["body_regions"] = sites
    return [(etype, ts, details)]


def note_text(r: Dict) -> str:
    """Plain text of a DocumentReference (text/plain or text/html attachments carried inline)."""
    import base64
    import html as _html
    parts = []
    for c in r.get("content", []):
        a = c.get("attachment") or {}
        ctype = str(a.get("contentType") or "text/plain").lower()
        if not a.get("data") or not ctype.startswith(("text/plain", "text/html", "text/rtf", "application/rtf")):
            continue
        try:
            data = base64.b64decode(a["data"])
        except (ValueError, TypeError):
            continue
        # The declared charset, else UTF-8, else the Korean legacy encoding (EUC-KR / CP949)
        declared = re.search(r"charset=([\w-]+)", ctype)
        raw = None
        for enc in ([declared.group(1)] if declared else []) + ["utf-8", "cp949"]:
            try:
                raw = data.decode(enc)
                break
            except (UnicodeDecodeError, LookupError):
                continue
        if raw is None:
            raw = data.decode("utf-8", errors="replace")
        if "rtf" in ctype:            # plain text out of RTF: drop control words and groups
            raw = re.sub(r"\\par[d]?\b", "\n", raw)
            raw = re.sub(r"\{\\\*[^{}]*\}|\\[a-zA-Z]+-?\d* ?|\\'[0-9a-f]{2}|[{}]", "", raw)
        if "html" in ctype:
            raw = _html.unescape(re.sub(r"<br\s*/?>|</p>|</li>|</div>", "\n", raw, flags=re.I))
            raw = re.sub(r"<[^>]+>", " ", raw)
        parts.append(raw)
    return "\n".join(parts)


def _map_document_reference(r: Dict) -> List[Tuple[str, str, Dict]]:
    """
    A clinician's note: each concrete plan in it ("repeat potassium in 1 week", "refer to cardiology",
    "3개월 후 흉부 CT") becomes an obligation (R048–R051), closed by the matching event.
    """
    if str(r.get("docStatus") or "").lower() in ("preliminary", "entered-in-error") \
            or str(r.get("status") or "").lower() in ("superseded", "entered-in-error"):
        return []                                 # a superseded version: its replacement carries the plans
    ts = _first(r.get("date"), ((r.get("context") or {}).get("period") or {}).get("start"))
    text = note_text(r)
    if not text.strip():
        return []
    note_type = _concept_text(r.get("type")) or r.get("description") or "Clinical note"
    setting = specialty_of(_concept_text((r.get("context") or {}).get("practiceSetting")) + " " + note_type)
    found = find_plans(text)
    out = []
    for i, p in enumerate(found["plans"]):
        if p.get("calendar_months") and ts:
            from .radiology import _calendar_due
            anchor = normalize_timestamp(ts)
            p["due_days"] = (_calendar_due(anchor, p["calendar_months"]) - anchor).total_seconds() / 86400
            p["interval_days"] = p["due_days"]
        rule = p["rule_id"]
        d: Dict[str, Any] = {
            "note_type": note_type, "plan": p, "plan_label": plan_label(p), "evidence_span": p["evidence"],
            "event_suffix": f"plan{i + 1}-{p['kind']}-{p['target'] or 'any'}",
        }
        if not p["tracked"]:
            d["condition"] = "note_plan_not_tracked"
            d["mapping"] = [f"DocumentReference→plan '{plan_label(p)}': not tracked ({p['reason']})"]
        else:
            d["condition"] = f"note_plan_{p['kind']}"
            d["rule_deadline_days"] = {rule: p["due_days"]}
            if p["kind"] == "lab" and p["target"]:
                d["followup_match"] = {rule: {"analyte": p["target"]}}
            if p["kind"] == "referral" and p["target"]:
                d["followup_match"] = {rule: {"specialty": p["target"]}}
            if p["kind"] == "visit":
                # A visit long before the planned interval is another visit, not this one ("RTC 6 months" is not
                # closed by tomorrow's dermatology appointment); a specialty, when known, must not differ.
                if p["interval_stated"] and p["interval_days"] >= 14:
                    d["followup_not_before_days"] = {rule: round(0.5 * p["interval_days"], 1)}
                spec = p["target"] or setting
                if spec:
                    d["followup_match"] = {rule: {"specialty": spec, "_lenient": True}}
            if p["kind"] == "imaging":
                d["followup_types"] = {rule: MODALITY_EVENTS.get(p["target"], [])}
                if p.get("regions"):
                    d["followup_regions"] = {rule: list(p["regions"])}
            d["mapping"] = [f"DocumentReference({note_type})→plan '{plan_label(p)}' → {rule}, due in "
                            f"{p['due_days']:g} days{'' if p['interval_stated'] else ' (no interval in the note: default)'}"]
        out.append((EventType.CLINICAL_NOTE_PLAN.value, ts, d))
    return out


MAPPERS = {
    "Observation": _map_observation,
    "DiagnosticReport": _map_diagnostic_report,
    "ServiceRequest": _map_service_request,
    "Appointment": _map_appointment,
    "Communication": _map_communication,
    "Encounter": _map_encounter,
    "MedicationRequest": _map_medication_request,
    "Procedure": _map_procedure,
    "Condition": _map_condition,
    "ImagingStudy": _map_imaging_study,
    "DocumentReference": _map_document_reference,
}


# ── Public API ───────────────────────────────────────────────────────────────

def _resources(bundle_or_resources: Any) -> Iterable[Dict]:
    if isinstance(bundle_or_resources, dict) and bundle_or_resources.get("resourceType") == "Bundle":
        for entry in bundle_or_resources.get("entry", []):
            if entry.get("resource"):
                yield entry["resource"]
    elif isinstance(bundle_or_resources, dict):
        yield bundle_or_resources
    else:
        yield from bundle_or_resources


def _full_url_map(bundle_or_resources: Any) -> Dict[str, str]:
    """Resolve only unambiguous Bundle aliases; never let entry order choose a patient."""
    full_urls: Dict[str, str] = {}
    if isinstance(bundle_or_resources, dict) and bundle_or_resources.get("resourceType") == "Bundle":
        entries = bundle_or_resources.get("entry", [])
        if not isinstance(entries, list):
            raise ValueError("Invalid FHIR Bundle entries")
        for entry in entries:
            if not isinstance(entry, dict) or not isinstance(entry.get("resource"), dict):
                raise ValueError("Invalid FHIR Bundle resource")
            r = entry["resource"]
            alias = entry.get("fullUrl")
            if alias is not None and not isinstance(alias, str):
                raise ValueError("Invalid FHIR Bundle alias")
            if alias and r.get("resourceType") and r.get("id"):
                target = f"{r['resourceType']}/{r['id']}"
                if alias in full_urls and full_urls[alias] != target:
                    raise ValueError("Conflicting FHIR Bundle aliases; human review required")
                full_urls[alias] = target
    return full_urls


def resolved_resources(bundle_or_resources: Any, source_identity=None) -> List[Dict]:
    """Independent resources with Bundle fullUrl references canonicalised.

    Validate before snapshots or loop-store mutation. Errors contain no input values.
    This does not infer identities for unresolved urns or identifier-only references.
    """
    import copy
    from .source_identity import validate_source_scope, canonical_reference
    validate_source_scope(bundle_or_resources, source_identity)
    full_urls = _full_url_map(bundle_or_resources)
    if isinstance(bundle_or_resources, dict):
        resources = list(_resources(bundle_or_resources))
    elif isinstance(bundle_or_resources, (list, tuple)):
        resources = list(bundle_or_resources)
    else:
        raise ValueError("Expected FHIR resources or a Bundle")
    for resource in resources:
        if (not isinstance(resource, dict) or not isinstance(resource.get("resourceType"), str)
                or not re.fullmatch(r"[A-Z][A-Za-z0-9]+", resource["resourceType"])
                or not isinstance(resource.get("id"), str)
                or not re.fullmatch(r"[A-Za-z0-9\-.]{1,64}", resource["id"])):
            raise ValueError("Invalid FHIR resource identity")
    resources = copy.deepcopy(resources)
    def resolve(node):
        if isinstance(node, dict):
            ref = node.get("reference")
            if isinstance(ref, str):
                node["reference"] = canonical_reference(ref, full_urls)
            for value in node.values():
                resolve(value)
        elif isinstance(node, list):
            for value in node:
                resolve(value)
    resolve(resources)
    return resources


def _with_full_urls(bundle_or_resources: Any, fn):
    """Run fn() with an unambiguous Bundle fullUrl → Type/id map."""
    token = _FULL_URLS.set(_full_url_map(bundle_or_resources))
    try:
        return fn()
    finally:
        _FULL_URLS.reset(token)


def bundle_to_events(bundle_or_resources: Any, evaluation_time: Any = None, source_identity=None) -> Tuple[Dict[str, List[Dict]], List[str]]:
    # Mappers, context, and version handling make multiple passes over resources.
    if not isinstance(bundle_or_resources, (dict, list, tuple)):
        bundle_or_resources = list(bundle_or_resources)
    from .source_identity import validate_source_scope
    validate_source_scope(bundle_or_resources, source_identity)
    events, warnings = _with_full_urls(bundle_or_resources, lambda: _bundle_to_events(bundle_or_resources, evaluation_time))
    if source_identity is not None:
        provenance = {str(r.get('resourceType')) + '/' + str(r.get('id')):
                      {'resource_type': r.get('resourceType'), 'logical_id': r.get('id'),
                       'version_id': (r.get('meta') or {}).get('versionId')}
                      for r in _resources(bundle_or_resources)}
        for trajectory in events.values():
            for event in trajectory:
                event['source_namespace'] = source_identity.key
                event['details']['source_identity'] = source_identity.descriptor()
                event['details']['source_resource'] = provenance.get(event.get('source'))
    return events, warnings


# ── report versions ──────────────────────────────────────────────────────────
# A preliminary report and the final report of the same study can arrive as two DiagnosticReport
# resources with different ids. Read separately, they open the same obligation twice. A draft
# version (preliminary / partial / registered) is replaced by a released version of the same
# report: same patient, same study (accession number, else the same orders) and same report code.
# Released versions never replace each other: a separate addendum resource may hold only the
# addendum text, and dropping the original would lose its findings.
REPORT_DRAFT_STATUSES = {"preliminary", "partial", "registered"}
_REPORT_RELEASED_STATUSES = {"final", "amended", "corrected", "appended"}


def _report_identity(r: Dict) -> Optional[str]:
    for i in r.get("identifier", []):
        types = {c.get("code") for c in (i.get("type") or {}).get("coding", [])}
        if i.get("value") and ("ACSN" in types or "accession" in str(i.get("system") or "").lower()):
            return f"accession:{i.get('system') or ''}|{i['value']}"
    orders = sorted(filter(None, (_ref_id(b, "ServiceRequest") for b in r.get("basedOn", []))))
    return "orders:" + ",".join(orders) if orders else None


def _report_code(r: Dict) -> str:
    codes = sorted(_codes(r.get("code")))
    return ",".join(codes) if codes else _concept_text(r.get("code")).strip().lower()


_RESULT_DRAFT_STATUSES = {"registered", "preliminary"}
_RESULT_RELEASED_STATUSES = {"final", "amended", "corrected"}


def _result_identity(r: Dict) -> Optional[str]:
    """One lab result sent as several Observation resources (preliminary, then final): same code, same
    collection time and, when given, the same specimen or order. Without a collection time two
    resources cannot be matched safely, so both are kept."""
    when = _first(r.get("effectiveDateTime"), (r.get("effectivePeriod") or {}).get("start"), r.get("effectiveInstant"))
    code = _report_code(r)
    if not when or not code:
        return None
    specimen = _ref_id(r.get("specimen") or {}, "Specimen") or ""
    orders = ",".join(sorted(filter(None, (_ref_id(b, "ServiceRequest") for b in r.get("basedOn", [])))))
    try:
        when = normalize_timestamp(when).isoformat()
    except (TypeError, ValueError):
        return None
    return f"{code}|{when}|{specimen}|{orders}"


def _superseded_reports() -> Dict[str, str]:
    """Draft versions replaced by a released version: reports (accession number or orders, and report
    code) and, the same way, lab results (code, collection time, specimen or order). Released versions
    never replace each other: an addendum or a correction may carry only part of the content."""
    groups: Dict[Tuple, List[Dict]] = defaultdict(list)
    for r in _CURRENT_RESOURCES.get():
        rtype, pid = r.get("resourceType"), _patient_id(r)
        if not r.get("id") or not pid:
            continue
        if rtype == "DiagnosticReport":
            ident = _report_identity(r)
            if ident:
                groups[(rtype, pid, ident, _report_code(r))].append(r)
        elif rtype == "Observation":
            ident = _result_identity(r)
            if ident:
                groups[(rtype, pid, ident)].append(r)
    out: Dict[str, str] = {}
    for (rtype, *_), versions in groups.items():
        draft, released_set = ((REPORT_DRAFT_STATUSES, _REPORT_RELEASED_STATUSES) if rtype == "DiagnosticReport"
                               else (_RESULT_DRAFT_STATUSES, _RESULT_RELEASED_STATUSES))
        released = [r for r in versions if str(r.get("status", "")).lower() in released_set]
        if not released:
            continue
        def release_instant(resource):
            value = _first(resource.get("issued"), resource.get("effectiveDateTime"),
                           (resource.get("meta") or {}).get("lastUpdated"))
            try:
                return normalize_timestamp(value)
            except (ValueError, TypeError):
                return None
        instants = [release_instant(r) for r in released]
        # Ambiguous ordering cannot establish which released record supersedes
        # a draft. Keep the draft visible for human reconciliation.
        if any(instant is None for instant in instants):
            continue
        newest = released[max(range(len(released)), key=lambda i: instants[i])]
        for r in versions:
            if str(r.get("status", "")).lower() in draft and r["id"] != newest["id"]:
                out[f"{rtype}/{r['id']}"] = f"{rtype}/{newest['id']}"
    return out


_CURRENT_RESOURCES: "contextvars.ContextVar[List[Dict]]" = contextvars.ContextVar("clinloop_resources", default=[])


def superseded_reports(bundle_or_resources: Any) -> Dict[str, str]:
    """Draft report versions replaced by a released version of the same report: {old source: new source}.
    The loop store uses this to retire loops an earlier version opened (LoopStore.supersede_sources)."""
    resources = list(_resources(bundle_or_resources))

    def run():
        token = _CURRENT_RESOURCES.set(resources)
        try:
            return _superseded_reports()
        finally:
            _CURRENT_RESOURCES.reset(token)
    return _with_full_urls(bundle_or_resources, run)


def _bundle_to_events(bundle_or_resources: Any, evaluation_time: Any = None) -> Tuple[Dict[str, List[Dict]], List[str]]:
    """
    Convert FHIR resources into ClinLoop events grouped by patient.

    Returns (events_by_patient, warnings). Resources that cannot be mapped
    (unsupported type, no patient, no timestamp) are skipped with a warning
    rather than silently dropped.
    """
    by_patient: Dict[str, List[Dict]] = defaultdict(list)
    warnings: List[str] = []
    uncertain_status_count = 0
    incomplete_patients = set()
    patients = _patient_context(bundle_or_resources, warnings)
    resources = list(_resources(bundle_or_resources))
    token = _CURRENT_RESOURCES.set(resources)
    try:
        superseded = _superseded_reports()
    finally:
        _CURRENT_RESOURCES.reset(token)

    for r in resources:
        rtype = r.get("resourceType", "?")
        rid = r.get("id", "?")
        if f"{rtype}/{rid}" in superseded:    # the released version of this report is read instead
            continue
        mapper = MAPPERS.get(rtype)
        explicit = _explicit_event_type(r)
        if mapper is None and not explicit:
            continue
        pid = _patient_id(r)
        if not pid:
            warnings.append("FHIR resource: no patient reference; skipped")
            continue
        status = _status(r)
        if status == "entered-in-error":
            continue
        try:
            mapped = mapper(r) if mapper else []
        except Exception as e:      # one malformed resource must not stop every other patient's monitoring
            warnings.append(f"FHIR resource: could not be read ({type(e).__name__}); skipped")
            incomplete_patients.add(pid)
            continue
        if rtype == 'Procedure' and not mapped:
            from .breast_semantics import breast_procedure_scope
            if breast_procedure_scope(r):
                incomplete_patients.add(pid)
                message = "Breast sampling semantics require human review; no completion mapped"
                if message not in warnings: warnings.append(message)
                # An explicit coarse event category cannot override a semantic veto.
                continue
        if explicit:
            ts = mapped[0][1] if mapped else _first(
                r.get("effectiveDateTime"), r.get("issued"), r.get("authoredOn"), r.get("sent"),
                r.get("start"), r.get("performedDateTime"))
            base = mapped[0][2] if mapped else {}
            mapped = [(explicit, ts, {**base, "mapping": [f"explicit extension→{explicit}"]})]
        if mapped and status == "unknown":
            # Count only: never echo resource IDs, source status strings or report text.
            uncertain_status_count += 1
        for etype, ts, details in mapped:
            if not ts:
                incomplete_patients.add(pid)
                if "FHIR resource: no timestamp; skipped" not in warnings:
                    warnings.append("FHIR resource: no timestamp; skipped")
                continue
            try:
                normalize_timestamp(ts)
            except (ValueError, TypeError):   # "10/01/2026": skipped with a warning, the rest of the feed goes on
                incomplete_patients.add(pid)
                if "FHIR resource: unreadable date; skipped" not in warnings:
                    warnings.append("FHIR resource: unreadable date; skipped")
                continue
            # Deterministic id: the same resource yields the same loop key on
            # every ingest, whatever order the bundle lists resources in.
            suffix = details.pop("event_suffix", None)   # several plans from one note
            from .closure_scope import resource_scope
            scope = resource_scope(r, norm_ref)
            if scope:
                details["closure_scope"] = scope
            by_patient[pid].append({
                "event_id": f"{rtype}/{rid}:{etype}" + (f":{suffix}" if suffix else ""),
                "patient_id": pid,
                "event_type": etype,
                "timestamp": ts,
                "details": details,
                "status": (("completed" if etype in REQUEST_EVENT_TYPES else "ordered")
                           if rtype == "ServiceRequest" and status in ("ordered", "completed") else status),
                "source": f"{rtype}/{rid}",
            })

    if uncertain_status_count:
        warnings.append(f"{uncertain_status_count} mapped resources have missing or unrecognised status; "
                        "completion requires human review")

    # A feed whose numeric results carry neither an interpretation code nor a reference range
    # cannot raise abnormal-result alerts at all: say so instead of looking reassuringly quiet
    numeric = [e for evs in by_patient.values() for e in evs
               if e["event_type"] == EventType.LAB_RESULT.value and isinstance(e["details"].get("value"), (int, float))]
    if len(numeric) >= UNFLAGGED_LABS_WARN_AT and not any(e["details"].get("flag") for e in numeric) \
            and not any(r.get("interpretation") or r.get("referenceRange") for r in _resources(bundle_or_resources)
                        if r.get("resourceType") == "Observation"):
        warnings.append(f"{len(numeric)} numeric lab results carry no interpretation flag and no reference range: "
                        "abnormal-result rules (R001, R002, R021, R022) cannot fire for them; ask the laboratory "
                        "interface to send OBX-8 / Observation.interpretation or reference ranges")

    for pid, events in by_patient.items():
        # PACS indexes and DICOM headers can describe the same study differently.
        # Retain each observation with stable provenance, but none may prove a
        # completed follow-up until the conflicting study metadata is reconciled.
        # Other duplicate identities still fail the graph's strict collision guard.
        import hashlib
        import json
        study_groups = defaultdict(list)
        for event in events:
            if event["source"].startswith("ImagingStudy/"):
                study_groups[event["event_id"]].append(event)
        for group in study_groups.values():
            variants = {json.dumps(e, sort_keys=True, default=str): e for e in group}
            if len(variants) < 2:
                continue
            for event in group:
                encoded = json.dumps(event, sort_keys=True, default=str)
                event["event_id"] += ":variant:" + hashlib.sha256(encoded.encode()).hexdigest()
                event["status"] = "unknown"
                event["details"]["review_note_all"] = "Conflicting imaging study records; human reconciliation required"
            message = "Conflicting imaging study records retained for review; excluded from completion evidence"
            if message not in warnings:
                warnings.append(message)
        _derive_context(events)
        decide_obligations(events, patients.get(pid, {}))
        # Patterns that depend on "now" (age reached by today) use the evaluation time, not the wall clock
        apply_patterns(events, {**patients.get(pid, {}), "evaluation_time": evaluation_time})
        apply_ai_review(events)
        if pid in incomplete_patients:
            # Feed incompleteness is a real review reason, independent of how
            # many unrelated events happen to exist. Do not invent skipped facts.
            for event in events:
                details = event["details"]
                note = "Some source resources could not be mapped; reconcile the complete record with a human reviewer"
                previous = details.get("review_note_all")
                details["review_note_all"] = (str(previous) + "; " + note) if previous else note
    return dict(by_patient), warnings


def _patient_context(bundle_or_resources: Any, warnings: Optional[List[str]] = None) -> Dict[str, Dict[str, Any]]:
    """Birth date and administrative sex per patient (for age- and sex-specific radiology guidance)."""
    out: Dict[str, Dict[str, Any]] = {}
    for r in _resources(bundle_or_resources):
        if r.get("resourceType") != "Patient" or not r.get("id"):
            continue
        ctx: Dict[str, Any] = {}
        birth = str(r.get("birthDate", ""))
        m = re.fullmatch(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", birth)
        try:
            if m:
                ctx["birth_date"] = datetime(int(m.group(1)), int(m.group(2) or 7), int(m.group(3) or 1))
            elif birth:
                raise ValueError
        except ValueError:
            message = "Patient birth date is invalid; age-dependent rules require human review"
            if warnings is not None and message not in warnings:
                warnings.append(message)
        if r.get("gender"):
            ctx["sex"] = str(r["gender"]).lower()
        out[r["id"]] = ctx
    return out


def _derive_context(events: List[Dict]) -> None:
    """
    Add facts that need more than one resource:
      * results finalised after the patient's latest prior discharge
        (R006 positive culture callback, R021 abnormal-result review);
      * drug-specific monitoring labs after a medication change (R010).
    """
    def ts(e):
        return normalize_timestamp(e["timestamp"])

    discharges = sorted(ts(e) for e in events if e["event_type"] == EventType.DISCHARGE.value
                        and is_fulfilling_status(e.get("status"), e.get("event_type")))

    # Liver imaging in a patient with HCC risk is surveillance, and starts the next interval
    risk_since = min((ts(e) for e in events if e["event_type"] == EventType.DIAGNOSIS.value
                      and e["details"].get("hcc_risk")
                      and is_fulfilling_status(e.get("status"), e.get("event_type"))), default=None)
    if risk_since is not None:
        for e in events:
            if e["event_type"] == EventType.LIVER_IMAGING.value and ts(e) >= risk_since \
                    and is_fulfilling_status(e.get("status"), e.get("event_type")):
                e["details"]["hcc_surveillance"] = True
    _merge_ed_into_admission(events, ts)
    stays = [(normalize_timestamp(e["details"]["arrived_at"]) - timedelta(hours=12), ts(e)) for e in events
             if e["event_type"] == EventType.DISCHARGE.value and e["details"].get("arrived_at")
             and is_fulfilling_status(e.get("status"), e.get("event_type"))]
    # An "outpatient" encounter lasting over a day is a stay in practice (mislabelled admissions are common)
    stays += [(ts(e), normalize_timestamp(e["details"]["period_end"])) for e in events
              if e["event_type"] == EventType.FOLLOWUP_APPOINTMENT.value and e["details"].get("period_end")
              and is_fulfilling_status(e.get("status"), e.get("event_type"))
              and normalize_timestamp(e["details"]["period_end"]) - ts(e) > timedelta(hours=24)]
    _mark_inpatient_starts(events, ts, stays)
    for e in events:          # results taken in hospital: the team at the bedside acts on them (motifs use this too)
        if e["event_type"] == EventType.LAB_RESULT.value and any(start <= ts(e) <= end for start, end in stays):
            e["details"]["in_stay"] = True
    _group_abnormal_results(events, ts, stays)
    _mark_renewals(events, ts)
    _mark_known_heart_failure(events, ts)
    _mark_guideline_context(events, ts)
    _mark_hdp_deliveries(events, ts)
    med_changes = [e for e in events if e["event_type"] == EventType.MEDICATION_CHANGE.value
                   and e["details"].get("condition") == "requires_monitoring"]
    derived: List[Dict] = []

    for e in events:
        if e["event_type"] not in (EventType.LAB_RESULT.value, EventType.CULTURE_RESULT.value):
            continue
        t = ts(e)
        # A result pending at discharge (Roy 2005): drawn by the time of discharge, resulted after it. When the
        # feed gives both times that is checked exactly; otherwise a result within 7 days of discharge is taken
        # as pending, and later ones are ordinary outpatient results (R001/R002)
        d_ = e["details"]
        if d_.get("collected") and d_.get("issued"):
            drawn, resulted = normalize_timestamp(d_["collected"]), normalize_timestamp(d_["issued"])
            prior = [d for d in discharges if drawn <= d < resulted]
        else:
            resulted = t
            prior = [d for d in discharges if d < t and (t - d).days <= 7]
        if prior and not any(start <= resulted <= end for start, end in stays):   # not back in hospital by then
            e["details"]["resulted_after_discharge"] = True
            if e["event_type"] == EventType.CULTURE_RESULT.value and e["details"].get("result") == "positive":
                e["details"].setdefault("condition", "positive_post_discharge")

        loinc = set(e["details"].get("loinc", []))
        analyte = e["details"].get("analyte")
        for med in med_changes:
            drug = med["details"].get("drug")
            if (loinc & DRUG_MONITORING_LOINC.get(drug, set()) or analyte in _MONITORING_ANALYTES.get(drug, set())) \
                    and ts(med) < t:
                derived.append({
                    **{k: v for k, v in e.items() if k != "details"},
                    "event_id": f"{e['source']}:followup_lab",
                    "event_type": EventType.FOLLOWUP_LAB.value,
                    "details": {"drug": drug, "analyte": analyte, "mapping": [f"{drug} monitoring lab→followup_lab"]},
                })
                break
    events.extend(derived)


_MONITORING_ANALYTES = {label: analytes for label, _, analytes, _ in DRUG_MONITORING}

# Numeric results without any flag or range, from which the feed is reported as unable to flag abnormal results
UNFLAGGED_LABS_WARN_AT = 20

# A prescription for the same drug and dose within this many days of the previous one is a renewal
RENEWAL_DAYS = 400
_HEART_FAILURE = re.compile(r"heart[ _]failure|\bchf\b|\bhfref\b|\bhfpef\b|심부전", re.I)


def _product(text: str) -> str:
    """The drug and form without its strength ('lisinopril oral tablet'), to compare doses of one product."""
    t = re.sub(r"\d+(?:\.\d+)?\s*(?:mg|mcg|µg|ug|g|ml|unt|units?|meq|%)?(?:/\s*(?:ml|mg|actuat|hr))?\b", " ", text.lower())
    return " ".join(t.split())


def _strength_mg(text: str) -> Optional[float]:
    m = re.search(r"(\d+(?:\.\d+)?)\s*mg\b", text or "", re.I)
    return float(m.group(1)) if m else None


def _mark_renewals(events: List[Dict], ts) -> None:
    """
    A renewal is not a medication change. EHRs write a new prescription for every refill or
    annual renewal; only a new drug, a restart after a long gap, or a new dose makes monitoring
    labs (R010) or an INR recheck due.
    """
    last: Dict[Tuple[str, str, str], datetime] = {}
    meds = [e for e in events if e["event_type"] == EventType.MEDICATION_CHANGE.value and e["details"].get("drug")]
    for e in sorted(meds, key=ts):
        d = e["details"]
        key = (d["drug"], d.get("medication") or "", d.get("dose") or "")
        prev, last[key] = last.get(key), ts(e)
        if prev is not None and (ts(e) - prev).days <= RENEWAL_DAYS and d.get("condition"):
            d.pop("condition")
            d["renewal"] = True
            d["mapping"] = d.get("mapping", []) + [
                f"same {d['drug']} and dose as {prev.date()}: renewal, no new monitoring due"]
            continue
        # A lower strength of a drug already taken is a dose reduction: monitoring labs are for starts and
        # increases (an anticoagulant's INR is due after any change, so it is not exempt)
        if d.get("condition") == "requires_monitoring":
            strength = _strength_mg(d.get("medication") or "")
            product = _product(d.get("medication") or "")
            earlier = [_strength_mg(k[1]) for k, t in last.items()        # the same product and form only
                       if k[0] == d["drug"] and k != key and _product(k[1]) == product
                       and (ts(e) - t).days <= RENEWAL_DAYS]
            if strength is not None and earlier and all(x is not None and x > strength for x in earlier):
                d.pop("condition")
                d["dose_reduction"] = True
                d["mapping"] = d.get("mapping", []) + [f"{d['drug']} dose reduced: no new monitoring due"]


# An abnormal result of the same test in the same direction within this many days is a known abnormality
KNOWN_ABNORMAL_DAYS = 90


# Results that are indices or descriptive parts of a panel: shown with the panel, never a review of their own
_PANEL_INDEX = re.compile(r"\bmchc?\b|\bmcv\b|\brdw\b|anion gap|eosinophil|basophil|monocyte|lymphocyte|"
                          r"neutrophil|granulocyte|hyaline|\bcasts?\b|epithelial|bacteria\b|yeast|crystals|"
                          r"\bmpv\b|nrbc|reticulocyte|specific gravity|urobilinogen|\bph\b", re.I)
# A value this close to the reference limit (fraction of the limit) is borderline, not a new review
BORDERLINE_FRACTION = 0.10


def _minor_abnormality(d: Dict) -> Optional[str]:
    """Why an out-of-range result is not worth a review of its own, or None."""
    if _PANEL_INDEX.search(str(d.get("test") or "")):
        return "a panel index, reviewed with its panel"
    value, low, high = d.get("value"), d.get("ref_low"), d.get("ref_high")
    if isinstance(value, (int, float)):
        if isinstance(high, (int, float)) and high > 0 and high < value <= high * (1 + BORDERLINE_FRACTION):
            return f"borderline ({value} vs upper limit {high})"
        if isinstance(low, (int, float)) and low > 0 and low * (1 - BORDERLINE_FRACTION) <= value < low:
            return f"borderline ({value} vs lower limit {low})"
    return None


def _mark_inpatient_starts(events: List[Dict], ts, stays) -> None:
    """A drug started during a hospital stay is monitored there daily: R010 is for outpatient starts."""
    for e in events:
        d = e["details"]
        if e["event_type"] == EventType.MEDICATION_CHANGE.value and d.get("condition") == "requires_monitoring" \
                and any(start <= ts(e) <= end for start, end in stays):
            d.pop("condition")
            d["started_in_hospital"] = True
            d.setdefault("mapping", []).append("started during a hospital stay: monitored there, no R010")


def _group_abnormal_results(events: List[Dict], ts, stays) -> None:
    """
    Which abnormal (not critical) results open a "review and tell the patient" obligation (R001, R002, R021):
      * not one taken during a hospital or ED stay: the team at the bedside acts on it;
      * one review per blood draw: the abnormal results of one sample become one obligation, listed on it;
      * not a known abnormality: the same test abnormal in the same direction within 90 days.
    Critical values are never held back (R022 applies everywhere).
    """
    labs = sorted((e for e in events if e["event_type"] == EventType.LAB_RESULT.value
                   and e["details"].get("flag") in ("HIGH", "LOW", "ABNORMAL")), key=ts)
    last_abnormal: Dict[Tuple[str, str], datetime] = {}
    draws: Dict[datetime, Dict] = {}
    for e in labs:
        d, t = e["details"], ts(e)
        key = (str(d.get("analyte") or d.get("test") or "").lower(), d["flag"])
        resulted = normalize_timestamp(d["issued"]) if d.get("issued") else t
        if any(start <= t <= end and resulted <= end for start, end in stays):
            # Handled at the bedside; it does not make a later outpatient result "already known".
            # (Drawn in hospital but resulted after discharge is the pending-result case, R021: kept.)
            d["abnormal_handled"] = "taken during a hospital stay"
            d.setdefault("mapping", []).append(f"abnormal result not a new review: {d['abnormal_handled']}")
            continue
        minor = _minor_abnormality(d)
        if minor:
            d["abnormal_handled"] = minor
            d.setdefault("mapping", []).append(f"abnormal result not a new review: {minor}")
            continue
        prev = last_abnormal.get(key)
        last_abnormal[key] = t
        if prev is not None and t - prev <= timedelta(days=KNOWN_ABNORMAL_DAYS):
            d["abnormal_handled"] = f"known abnormal since {prev.date()}"
        elif t in draws:
            first = draws[t]
            first["details"].setdefault("panel_abnormal", []).append(
                f"{d.get('test')} {d.get('value', '')} {d.get('unit') or ''} ({d['flag'].lower()})".strip())
            d["abnormal_handled"] = f"reviewed with {first['details'].get('test')} from the same sample"
        else:
            draws[t] = e
            continue
        d.setdefault("mapping", []).append(f"abnormal result not a new review: {d['abnormal_handled']}")


def _merge_ed_into_admission(events: List[Dict], ts) -> None:
    """
    An emergency visit that ends in admission is one stay, not two discharges: the patient leaves the ED
    for a ward, not for home. Its discharge is dropped when an inpatient stay began during the ED visit
    or within 12 hours of it (otherwise post-discharge rules such as R014 and R023 would fire twice).
    """
    stays = [e for e in events if e["event_type"] == EventType.DISCHARGE.value and e["details"].get("arrived_at")
             and is_fulfilling_status(e.get("status"), e.get("event_type"))]
    drop = []
    for e in stays:
        start, end = normalize_timestamp(e["details"]["arrived_at"]), ts(e)
        # Another stay began during this one (or within 12 hours of its end) and lasted longer: the patient
        # moved on (ED → ward, or two overlapping encounters for one admission); only the last end is a discharge
        if any(x is not e and start <= normalize_timestamp(x["details"]["arrived_at"]) <= end + timedelta(hours=12)
               and ts(x) > end for x in stays):
            drop.append(e)
    for e in drop:
        events.remove(e)


def _mark_hdp_deliveries(events: List[Dict], ts) -> None:
    """A delivery stay in a woman diagnosed with a hypertensive disorder of this pregnancy: postpartum BP check (R024)."""
    hdp = [(ts(e), str(e["details"].get("diagnosis", ""))) for e in events
           if e["event_type"] == EventType.DIAGNOSIS.value and _HDP.search(str(e["details"].get("diagnosis", "")))]
    for e in events:
        d = e["details"]
        if e["event_type"] != EventType.DISCHARGE.value or not d.get("obstetric"):
            continue
        found = [txt for t, txt in hdp if timedelta(0) <= ts(e) - t <= timedelta(days=300)]
        if found:
            d["extra_conditions"] = list(d.get("extra_conditions") or []) + ["hypertensive_disorder_pregnancy"]
            if any(_HDP_SEVERE.search(x) for x in found):
                d["severe_hypertension"] = True
            d.setdefault("mapping", []).append(f"delivery after '{found[-1]}' → postpartum BP check")


def _mark_known_heart_failure(events: List[Dict], ts) -> None:
    """A heart-failure admission in a patient already known to have heart failure is not a new diagnosis (R016)."""
    known = sorted([ts(e) for e in events if e["event_type"] == EventType.DIAGNOSIS.value
                    and _HEART_FAILURE.search(str(e["details"].get("diagnosis", "")))]
                   + [ts(e) for e in events if e["event_type"] == EventType.DISCHARGE.value
                      and _HEART_FAILURE.search(str(e["details"].get("primary_diagnosis", "")))])
    for e in events:
        if e["event_type"] != EventType.DISCHARGE.value \
                or not _HEART_FAILURE.search(str(e["details"].get("primary_diagnosis", ""))):
            continue
        # Known before this stay: "acute on chronic" / "chronic" heart failure, an earlier HF discharge,
        # or an HF diagnosis over 30 days before
        t = ts(e)
        if "chronic" in str(e["details"].get("primary_diagnosis", "")).lower() or \
                any(k < t - timedelta(days=30) for k in known) or \
                any(x["event_type"] == EventType.DISCHARGE.value and ts(x) < t and x is not e
                    and _HEART_FAILURE.search(str(x["details"].get("primary_diagnosis", ""))) for x in events):
            e["details"]["known_heart_failure"] = True
            e["details"].setdefault("mapping", []).append("heart failure known before this stay: not a new diagnosis")


# Exposure, prophylaxis or a test being ruled out is not a diagnosis
_NOT_A_DIAGNOSIS = re.compile(r"exposure|exposed|contact|prophyla|\bPrEP\b|\bPEP\b|screening|at risk|risk of|rule out|\br/o\b|"
                              r"suspected|vaccinat|immuni[sz]|노출|예방|선별|의심", re.I)
_KNOWN_HIV = re.compile(r"\bhiv\b|human immunodeficiency|\baids\b|에이즈|인체\s*면역\s*결핍", re.I)
_KNOWN_HBV = re.compile(r"hepatitis b|\bhbv\b|chronic hepatitis b|b형\s*간염", re.I)
_KNOWN_LV_DYSFUNCTION = re.compile(r"heart failure|\bhfr?ef\b|\bchf\b|cardiomyopath|ventricular (?:systolic )?dysfunction|"
                                   r"심부전|심근\s*병증|좌심실\s*기능\s*(?:저하|부전)", re.I)


def _mark_guideline_context(events: List[Dict], ts) -> None:
    """
    Context for R060, R061, R063 and R065, which needs more than one resource:
      * a reactive HIV screen or a positive HBsAg in a patient already diagnosed is not new (R060, R061);
      * an LVEF ≤ 40 % in a patient with known heart failure, cardiomyopathy or an earlier low EF is not new (R065);
      * one colonoscopy: its endoscopy and pathology reports open one surveillance obligation, dated at the
        colonoscopy, with the shortest interval (R063).
    """
    diagnoses = [(ts(e), str(e["details"].get("diagnosis", ""))) for e in events
                 if e["event_type"] == EventType.DIAGNOSIS.value and e["timestamp"]]
    hf_discharges = [ts(e) for e in events if e["event_type"] == EventType.DISCHARGE.value
                     and _HEART_FAILURE.search(str(e["details"].get("primary_diagnosis", "")))]
    for e in events:
        d = e["details"]
        cond = d.get("condition")
        if e["event_type"] == EventType.LAB_RESULT.value and cond in ("hiv_screen_reactive", "hbsag_positive"):
            known = _KNOWN_HIV if cond == "hiv_screen_reactive" else _KNOWN_HBV
            if any(t <= ts(e) and known.search(text) and not _NOT_A_DIAGNOSIS.search(text) for t, text in diagnoses):
                d.pop("condition", None)
                d.setdefault("mapping", []).append("already diagnosed (problem list): not a new result to act on")
        if e["event_type"] == EventType.ECHOCARDIOGRAM.value and "reduced_ejection_fraction" in (d.get("extra_conditions") or []):
            t = ts(e)
            earlier_low_ef = any(x is not e and x["event_type"] == EventType.ECHOCARDIOGRAM.value and ts(x) < t
                                 and isinstance(x["details"].get("lvef"), (int, float)) and x["details"]["lvef"] <= 40
                                 for x in events)
            if earlier_low_ef or any(k <= t for k in hf_discharges) or \
                    any(k <= t and _KNOWN_LV_DYSFUNCTION.search(text) for k, text in diagnoses):
                d["extra_conditions"] = [c for c in d["extra_conditions"] if c != "reduced_ejection_fraction"]
                d.setdefault("mapping", []).append("reduced EF already known (heart failure / cardiomyopathy / earlier echo): R065 not opened")

    # One colonoscopy, one surveillance obligation
    findings = sorted((e for e in events if e["event_type"] == EventType.COLONOSCOPY_FINDING.value
                       and e["details"].get("condition") == "colonoscopy_surveillance"), key=ts)
    scopes = sorted(ts(e) for e in events if e["event_type"] == EventType.COLONOSCOPY.value and e["timestamp"])
    groups: List[List[Dict]] = []
    for f in findings:
        if groups and ts(f) - ts(groups[-1][0]) <= timedelta(days=30):
            groups[-1].append(f)
        else:
            groups.append([f])
    for group in groups:
        first = ts(group[0])
        index = [t for t in scopes if first - timedelta(days=30) <= t <= first]
        keep = min(group, key=lambda f: f["details"]["rule_deadline_days"]["R063"])
        # Cancer found on any report of this colonoscopy: the cancer pathway applies, not surveillance
        if any(x["event_type"] == EventType.PATHOLOGY_RESULT.value and x["details"].get("colon_cancer")
               and first - timedelta(days=1) <= ts(x) <= first + timedelta(days=30) for x in events):
            for f in group:
                f["details"].pop("condition", None)
                f["details"].setdefault("mapping", []).append("cancer on the pathology of this colonoscopy: cancer pathway (R009)")
            continue
        for f in group:
            if f is not keep:
                f["details"].pop("condition", None)
                f["details"].setdefault("mapping", []).append("same colonoscopy as another report: one obligation")
        reasons = [str(f["details"].get("evidence_span")) for f in group if f["details"].get("evidence_span")]
        keep["details"]["evidence_span"] = "; ".join(dict.fromkeys(reasons))
        anchor = index[0] if index else first
        if anchor != ts(keep):
            keep["timestamp"] = anchor.isoformat()
            keep["details"].setdefault("mapping", []).append(f"interval counted from the colonoscopy on {anchor.date()}")


def patient_names(resources: List[Dict], patient_id: str) -> List[str]:
    """The patient's own name forms, to remove them from text sent to a model."""
    names: List[str] = []
    for r in resources:
        if r.get("resourceType") != "Patient" or r.get("id") != patient_id:
            continue
        for n in r.get("name", []):
            given = list(n.get("given") or [])
            family = n.get("family") or ""
            names += [n.get("text") or "", family, *given, " ".join(given + [family]).strip(),
                      (family + "".join(given)).strip(), (family + " " + " ".join(given)).strip()]
    return [x for x in dict.fromkeys(names) if x and len(x) >= 2]


def patient_strata(bundle_or_resources: Any, as_of: Optional[datetime] = None) -> Dict[str, Dict[str, str]]:
    """
    Equity strata from Patient resources: decade age group, preferred
    language and sex. Used only to stratify the open-loop rate (never to
    rank patients). Names, addresses and identifiers are not read.
    """
    as_of = as_of or datetime.now()
    strata: Dict[str, Dict[str, str]] = {}
    for r in _resources(bundle_or_resources):
        if r.get("resourceType") != "Patient" or not r.get("id"):
            continue
        s: Dict[str, str] = {}
        birth = str(r.get("birthDate", ""))
        if re.match(r"^\d{4}", birth):
            age = as_of.year - int(birth[:4])
            s["age_group"] = "80+" if age >= 80 else f"{(age // 10) * 10}s"
        for comm in r.get("communication", []):
            lang = _codes(comm.get("language")) or {_concept_text(comm.get("language"))}
            if lang:
                s["language"] = sorted(lang)[0]
                if comm.get("preferred"):
                    break
        if r.get("gender"):
            s["sex"] = r["gender"]
        strata[r["id"]] = s
    return strata
