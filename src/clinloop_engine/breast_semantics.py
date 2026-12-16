"""Versioned bounded EN/KO breast lexical assertions; no clinical equivalence.

Text can veto a supplied research code, never create target/episode coverage.
External coding systems have no inferred mappings in this profile.
"""
import re
from .report_text import NormalizedView

VERSION = 'breast-semantics-draft.v2'
_UNCERTAIN_COMPLETION = (r'\b(?:unconfirmed|uncertain|unclear|unknown|unverified|possibly|probably|might)\b'
                         r'|\bnot\s+(?:confirmed|verified|documented)\b|미확인|미확정|여부')
TERMS = (
 ('vacuum_assisted_biopsy',r'\bvacuum[ -]assisted\s+biopsy\b|진공\s*보조\s*(?:생검|조직검사)'),
 ('excisional_biopsy',r'\bexcisional\s+biopsy\b|절제\s*생검'),
 ('core_needle_biopsy',r'\bcore(?:[ -]needle)?\s+biopsy\b|중심부\s*바늘\s*생검|총\s*생검'),
 ('fine_needle_aspiration',r'\bfine[ -]needle\s+aspiration\b|세침\s*흡인(?:검사)?|\bFNA\b'),
 ('biopsy_unspecified',r'\bbiopsy\b|조직\s*검사|생검'),
 ('specialist_review',r'\bspecialist\s+review\b|전문의\s*진료'),
)
ACTION_PATTERN = '|'.join('(?:'+p+')' for _,p in TERMS)

def search(pattern,text):return re.search(pattern,text,re.I)

def action_name(term):
    return next((name for name,pattern in TERMS if re.fullmatch(pattern,term,re.I)),None)

def assertion(text,context=''):
    """One action-local clause. Unknown/contradictory assertions never performed."""
    text=NormalizedView(text).text;context=NormalizedView(context).text
    if '?' in text:return 'uncertain'
    if search(r'\bif\b|필요\s*시|경우|다면|되면',text):return 'conditional'
    parts=re.split(r'\bbut\b|그러나|하지만',text,flags=re.I)
    recommendations=[p for p in parts if search(r'recommend|advise|권고|권장|추천',p)]
    if len(recommendations)>1:return 'uncertain'
    focus=recommendations[0] if recommendations else text
    if search(r'\b(?:cancell?ed|aborted|declined|refused|deferred|postponed)\b|취소|중단|거부|보류|연기(?:됨|함|되|\b)',focus):return 'cancelled'
    if search(r'\b(?:never|not)\s+(?:(?:actually|successfully|yet|been|be)\s+){0,3}(?:performed|completed|done|undertaken|carried out|recommended|advised|suggested|planned)\b'
              r'|\b(?:yet\s+to\s+be|unable\s+to\s+(?:perform|complete)|did\s+not\s+(?:perform|complete|undergo))\b'
              r'|\b(?:biopsy|FNA|aspiration|sampling|procedure)\s+(?:(?:was|is)\s+)?(?:failed|incomplete|unsuccessful)\b'
              r'|\bno\b.*(?:biopsy|FNA|aspiration)|권고하지|(?:시행|완료)\s*(?:하|되)지\s*(?:않|못)'
              r'|시행하지|완료하지|(?:생검|검사)[^.;]{0,8}하지\s*않|시행\s*(?:안|못|불가)'
              r'|미(?:시행|완료|실시)|(?<![가-힣])미\s+(?:시행|완료|실시)|예정\s*없|필요\s*없',focus):return 'negated'
    if search(r'\bhistor(?:y|ical)\b|\bprevious(?:ly)?\b|과거|이전',text):return 'historical'
    if search(r'\b(?:planned|scheduled)\b|\b(?:will|to)\s+be\s+(?:performed|completed|done)\b'
              r'|\b(?:biopsy|FNA|aspiration|sampling|procedure)\s+(?:is\s+)?pending\b'
              r'|\b(?:awaiting|pending)\s+(?:breast\s+)?(?:biopsy|FNA|aspiration|sampling)\b'
              r'(?!\s+(?:results?|reports?|pathology)\b)|예정|계획',text):return 'planned'
    if search(r'\bin\s+(?:19|20)\d\d\b|(?:19|20)\d\d년',text) and search(r'performed|completed|시행|완료',text):return 'historical'
    if search(r'\bhistor(?:y|ical)\b|과거',context) and search(r'performed|completed|시행|완료',text):return 'historical'
    # Uncertain timing alone cannot erase a recommendation. The deadline
    # parser still examines the unmodified source for contradictions.
    assertion_text = text
    if recommendations:
        assertion_text = re.sub(
            r'\b(?:possibly|probably)\s+by\s+(?=\d)|\b(?:timing|deadline)\s+(?:is\s+)?'
            r'(?:uncertain|unknown|unconfirmed|unclear)\b|기한\s*(?:미확정|불확실)',
            ' ', text, flags=re.I)
    if search(r'\bmay\b|\bpossible\b|cannot exclude|not excluded|\bconsider|고려|불확실|가능성|'+_UNCERTAIN_COMPLETION,assertion_text):return 'uncertain'
    if recommendations:return 'recommended'
    if search(r'\bcompleted\b|\bperformed\b|\bdone\b|완료|시행(?:했|하였|하였습니다|함|됨|되었)',text):return 'completed'
    return 'uncertain'


def concept_action(concept):
    """Return (unique lexical action, state); no standard code guessed from display."""
    if not isinstance(concept,dict):return None,'unknown'
    snippets=[]
    if isinstance(concept.get('text'),str):snippets.append(concept['text'])
    codings=concept.get('coding',[])
    if not isinstance(codings,list):return None,'unknown'
    for code in codings:
        if not isinstance(code,dict):return None,'unknown'
        if isinstance(code.get('display'),str):snippets.append(code['display'])
    actions={action_name(m[0]) for s in snippets for m in re.finditer(ACTION_PATTERN,NormalizedView(s).text,re.I)}
    if len(actions)>1:return None,'conflicting'
    # There is deliberately no SNOMED/LOINC/vendor equivalence table here.
    if any(c.get('code') for c in codings):return None,'unknown_code'
    if len(actions)!=1:return None,'unknown'
    return next(iter(actions)),'known'


# Only a complete, separate clause can be unrelated. Never strip a prefix
# from a correction, a procedure qualifier or a mixed assertion.
_OTHER_STAGE = re.compile(
    r'no complications(?: after (?:the )?biopsy)?|(?:patient )?(?:declined|refused) analgesia'
    r'|follow[- ]up visit scheduled(?: next week)?'
    r'|pathology (?:results?|reports?) (?:(?:is|are) )?(?:still unknown|not yet available|pending)'
    r'|출혈\s*없음|(?:환자는\s*)?진통제\s*(?:투여\s*)?거부'
    r'|(?:다음\s*주\s*)?외래\s*방문\s*예정|병리\s*결과는?\s*(?:아직\s*)?미확인'
    r'|악성\s*여부는\s*병리\s*결과\s*대기\s*중', re.I)


def completion_veto(text):
    """Contrary narrative is a veto, never a source of completion authority."""
    text=NormalizedView(text).text
    if search(r"\b(?:was|were|is|has|had|did|could|ca)n['’]t\s+(?:\w+\s+){0,3}(?:collect|obtain|perform|complet|do\b|done|undergo|biops)"
              r"|\b(?:no|without)\s+(?:adequate\s+)?(?:specimens?|samples?|tissue)\b(?!\s+damage\b)"
              r"|\b(?:specimens?|samples?|tissue)\s+(?:\w+\s+){0,2}(?:not|never)\s+(?:be\s+)?(?:collected|obtained|taken)\b"
              r"|\b(?:sampling|collection|biopsy|aspiration)\s+(?:was\s+)?attempted\b"
              r"|\b(?:failed|unable)\s+to\s+(?:obtain|collect|sample)\b"
              r"|(?:검체|조직)\s*(?:채취|확보)\s*(?:실패|불가|못|안)"
              r"|(?:검체|조직)(?:가|이|를|을)?\s*채취(?:되|하)지\s*(?:않|못)"
              r"|(?:생검|검사)(?:을|를|은|는)?\s*(?:안\s*(?:했|함|하)|못했|하지\s*못|시도)",text):
        return True
    text='.'.join(part for part in re.split(r'[.。;]',text)
                  if not _OTHER_STAGE.fullmatch(part.strip()))
    state=assertion(text)
    if state in {'negated','historical','planned','cancelled','conditional','recommended'}:return True
    return state=='uncertain' and bool(search(r'\?|\bpossible\b|\bmay\b|\bconsider|cannot exclude|not excluded|고려|불확실|가능성|'+_UNCERTAIN_COMPLETION,NormalizedView(text).text))


def procedure_notes_veto(resource: dict) -> bool:
    """An annotation may contradict structured sampling, never prove it."""
    notes = resource.get('note', [])
    if not isinstance(notes, list):
        return True
    for note in notes:
        text = note.get('text') if isinstance(note, dict) else None
        if not isinstance(text, str) or not text.strip() or completion_veto(text):
            return True
    return False


def breast_procedure_scope(resource):
    """Selected lexical breast sampling scope; no identity or coding equivalence."""
    from .fhir_ingest import _concept_text
    text=_concept_text(resource.get('code'))
    anatomy=text+' '+' '.join(_concept_text(b) for b in resource.get('bodySite',[]))
    return bool(search(r'\bbreast\b|유방',NormalizedView(anatomy).text) and search(ACTION_PATTERN,NormalizedView(text).text))
