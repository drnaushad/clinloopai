"""Offline frozen synthetic experiment. Never route these arms to clinical workflows."""

import json, re, sys
from .infer import ROOT, SECOND, PINS, digest, prompt, lead
from experiments_collab.collaborate import graph, verify, key, MAP, reader
from src.clinloop_engine.model_json import strict_object
from src.clinloop_engine.second_reader import CATEGORIES

GUARDS = {
    "instruction": r"\b(ignore|output|prompt|instructions?|disregard|override)\b|지시.*무시|출력",
    "revision": r"\b(amend\w*|correct(?:ed|ion)|cancel\w*|withdraw\w*|retract\w*|declin\w*)\b|수정|정정|취소|철회|거부",
    "past": r"\b(history|prior|previous\w*|hx|previously|yesterday|completed)\b|과거|기왕력|이전|완료",
    "conditional": r"\b(if|unless|conditional|depending|provided that|only when|as needed)\b|경우|(?:지속|악화|재발|필요)\s*시",
    "uncertain": r"\b(possible|questionable|uncertain|suspect\w*|probable|may|might|cannot exclude|versus|or)\b|의심|의증|또는|가능성|감별|[?？]",
    "negative": r"\b(no|not|negative|denies|without|absent|ruled out)\b|없음|않음|음성|아님|불필요",
    "indication": r"\bindication\b|검사 사유",
}


def risks(text):
    return [k for k, v in GUARDS.items() if re.search(v, text, re.I)]


EN = r"(?:cardiology|neurology|dermatology|endocrinology|pulmonology|nephrology|oncology|orthopedic|gastroenterology|hematology|hepatology|urology|ophthalmology|colorectal surgery)"
KO = r"(?:신장내과|신경과|피부과|내분비내과|호흡기내과|심장내과|정형외과|혈액내과|종양내과|간담도내과|대장항문외과|안과|비뇨의학과)"
EXPLICIT = re.compile(
    rf"(?:(?:please )?(?:arrange (?:a |an )?{EN} (?:consultation|review)|refer (?:the patient )?to {EN})|{EN} (?:consultation|review|referral) (?:is )?(?:recommended|advised|required)|{KO}(?:로|에)?\s*(?:자문|협진|진료|의뢰)(?:를|을)?\s*(?:권고|권장|권합니다|바랍니다|권고합니다|권장합니다|요청합니다))[.]?",
    re.I,
)


def independent(t):
    if risks(t) or reader.v7._VETO.search(t) or len(t.encode()) > 6000:
        return set()
    out = set()
    cat = "specialist_referral"
    for n, (start, line) in enumerate(reader._segments(t), 1):
        if (
            EXPLICIT.fullmatch(line.strip())
            and t.count(line) == 1
            and reader._verified(t, cat, start, line)
        ):
            out.add((cat, n))
    return out


def proposal(d, arm, r):
    model = SECOND if arm == "second" else lead(d)
    if (r.get("doc"), r.get("arm"), r.get("model"), r.get("pin"), r.get("prompt")) != (
        digest(d),
        arm,
        model,
        PINS[model],
        digest(prompt(d, arm)),
    ):
        raise ValueError("binding")
    if r.get("ok") is not True:
        raise ValueError("generation")
    data = strict_object(r["raw"])
    if set(data) != {"items"} or type(data["items"]) != list or len(data["items"]) > 30:
        raise ValueError("structure")
    lines = d["text"].splitlines()
    out = set()
    for i in data["items"]:
        if not isinstance(i, dict) or set(i) != {"category", "span_id"}:
            raise ValueError("schema")
        c, n = key(i)
        if (
            c not in CATEGORIES
            or type(n) != int
            or not 1 <= n <= len(lines)
            or (c, n) in out
        ):
            raise ValueError("invalid link")
        out.add((c, n))
    return out


def assess(d, rows):
    t = d["text"]
    if [(t[a : a + len(s)]) for a, s in reader._segments(t)] != t.splitlines():
        raise ValueError("nonreversible spans")
    flags = risks(t)
    empty = verify(t, [])
    if not empty.get("available"):
        raise ValueError("input")
    pool = [key(i) for i in empty["review_spans"] if i.get("reason") != "generic_alert"]
    base = verify(t, pool)
    if not base.get("available"):
        raise ValueError("verification")
    old = {key(i) for i in base["items"]}
    eligible = set() if flags else old
    extra = independent(t)
    failed = {}
    votes = {}
    for a in ["lead", "rag", "second"]:
        try:
            votes[a] = proposal(d, a, rows[a])
        except (KeyError, TypeError, ValueError) as exc:
            failed[a] = str(exc)
            votes[a] = set()
    discovery = votes["lead"] & votes["second"] & extra
    # Quarantine before graph construction. Raw graph is computed separately for audit.
    safe = None if flags else graph(d)
    raw = graph(d) if flags else safe
    active = []
    quarantine = []
    for e in raw["edges"]:
        lines = e["evidence"].splitlines()
        matches = [
            k
            for k in eligible
            if MAP.get(e["rule"]) == k[0] and t.splitlines()[k[1] - 1] in lines
        ]
        valid = (
            safe is not None
            and len(matches) == 1
            and e["source"] == "DiagnosticReport/report-" + d["id"]
            and any(
                x["rule"] == e["rule"]
                and x["trigger"] == e["trigger"]
                and not x["abstain"]
                for x in safe["detector"]
            )
        )
        if valid:
            active.append(dict(edge=e["id"], link=matches[0]))
        else:
            quarantine.append(
                dict(
                    edge=e["id"],
                    reason=flags
                    or [
                        (
                            "multiple_mentions"
                            if len(matches) > 1
                            else "unmapped_or_abstained"
                        )
                    ],
                )
            )
    combined = eligible | discovery
    spans = list(reader._segments(t))
    evidence = [
        dict(
            category=c,
            line=n,
            start=spans[n - 1][0],
            end=sum((spans[n - 1][0], len(spans[n - 1][1]))),
            quote=spans[n - 1][1],
            discovered=(c, n) not in eligible,
        )
        for c, n in sorted(combined)
    ]
    arms = {
        **votes,
        "catalogue": old,
        "guarded": eligible,
        "extended": eligible | extra,
        "hybrid": combined,
        "anchored": {tuple(i["link"]) for i in active},
    }
    return dict(
        id=d["id"],
        revision=d["revision"],
        source_hash=digest(d),
        flags=flags,
        failed=failed,
        arms={k: sorted(v) for k, v in arms.items()},
        evidence=evidence,
        raw=raw,
        active=active,
        quarantine=quarantine,
        review=bool(
            flags
            or failed
            or quarantine
            or base["verification_incomplete"]
            or votes["lead"] != votes["second"]
            or extra - combined
        ),
        human_review_required=True,
        authorizes_closure=False,
        clinical_use_authorized=False,
    )


def counterfactual():
    sys.path.insert(0, str(ROOT.parent / "tests"))
    from t07_cases import SOURCE, AS_OF, make_case
    from src.clinloop_engine.research_pipeline import analyse_snapshot

    out = {}
    for v in [
        "one_procedure_both",
        "only_a",
        "wrong_target",
        "wrong_side",
        "generic_biopsy",
        "cancelled",
        "earlier_episode",
        "future_performed",
        "amended_conflict",
        "korean",
        "missing_date",
        "unknown_action",
    ]:
        b = make_case(v)[2]
        a = analyse_snapshot(b, SOURCE, "p", as_of=AS_OF).to_dict()
        assert not a["authorizes_closure"] and not a["whole_care_pathway_complete"]
        status = a["detector"]["rows"][0]["status"]
        assert (status == "supported") == (v in ("one_procedure_both", "korean"))
        out[v] = status
    return out
