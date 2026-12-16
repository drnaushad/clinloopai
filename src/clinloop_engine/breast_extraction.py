"""Inactive T06 bounded breast narrative extraction. Never a closure decision.

Document mentions are not longitudinal lesions. This deterministic profile keeps
exact original codepoint spans and abstains from unspecified target assignment.
No caller in the existing clinical engine imports this module.
"""
from __future__ import annotations
from dataclasses import dataclass, replace, field
import re
from .clinical_identity import (DocumentRevision, EvidenceSpan, Anatomy, Measurement,
    Cardinality, ReferenceLink, SourceReference, _require)
from .obligation_instances import (FindingMention, TargetGroup, CoverageRequirement,
    Deadline, ObligationInstance)

from .report_text import NormalizedView
from .breast_semantics import ACTION_PATTERN, action_name, assertion as action_assertion

VERSION = 'breast-text-draft.v2'
_FLAGS = re.I

def _search(pattern, text):
    return re.search(pattern, text, _FLAGS)

_TARGET = r'\b(?:mass(?:es)?|lesions?)\b|종괴|병변'
_ACTION = ACTION_PATTERN
_LABEL = r'(?:\bmass|\blesion|종괴|병변)\s+([A-Z]|[0-9]+)(?![A-Za-z0-9]|\s*(?:mm|cm)\b)'
_BIRADS = r'\bBI[ -]?RADS\s*[:=-]?\s*([0-6](?:[ABC])?)\b'
_CLOCK = r'\b(?:1[0-2]|[1-9])\s*o[’\x27]?clock\b|(?:1[0-2]|[1-9])\s*시\s*(?:방향)?'
_QUADRANT = r'\b(?:upper|lower)\s+(?:outer|inner)\s+quadrant\b|(?:상외측|상내측|하외측|하내측)\s*(?:사분면)?'
_REF = r'(?:https?://[^\s,;]+/)?(?:Specimen|BodyStructure|ServiceRequest|Encounter|EpisodeOfCare)/[A-Za-z0-9.-]{1,64}(?:/_history/[A-Za-z0-9.-]{1,64})?'

@dataclass(frozen=True)
class Assessment:
    value: str
    evidence: EvidenceSpan

@dataclass(frozen=True)
class BreastFinding:
    mention: FindingMention
    birads: Assessment | None = None
    clock: EvidenceSpan | None = None
    quadrant: EvidenceSpan | None = None
    label: str | None = None
    references: tuple[SourceReference, ...] = ()

@dataclass(frozen=True)
class ActionFact:
    action: str
    assertion: str
    evidence: EvidenceSpan
    finding_ids: tuple[str, ...] = ()
    group_id: str | None = None

@dataclass(frozen=True)
class ReportExtraction:
    revision: DocumentRevision
    findings: tuple[BreastFinding, ...]
    actions: tuple[ActionFact, ...]
    groups: tuple[TargetGroup, ...]
    obligations: tuple[ObligationInstance, ...]
    report_assessments: tuple[Assessment, ...]
    issues: tuple[str, ...]
    completeness: str = field(default='not_established',init=False)
    authorizes_closure: bool = field(default=False,init=False)
    @property
    def recommendations(self):
        return tuple(a for a in self.actions if a.assertion in {'recommended','conditional','uncertain'})
    def to_dict(self):
        def span(s):
            return None if s is None else {'start':s.start,'end':s.end,'quote':s.quote,'revision_id':s.revision.id}
        return {'profile':VERSION,'revision_id':self.revision.id,'original_text':self.revision.original_text,
            'source_namespace':self.revision.patient.namespace,'patient_id':self.revision.patient.local_id,
            'findings':[{'id':f.mention.id,'evidence':span(f.mention.evidence),'assertion':f.mention.assertion,
              'laterality':f.mention.anatomy.laterality,'label':f.label,'clock':span(f.clock),'quadrant':span(f.quadrant),
              'measurements':[{'value':m.value,'unit':m.unit,'evidence':span(m.evidence)} for m in f.mention.measurements],
              'birads':None if f.birads is None else {'value':f.birads.value,'evidence':span(f.birads.evidence)},
              'references':[r.reference for r in f.references]} for f in self.findings],
            'actions':[{'action':a.action,'assertion':a.assertion,'evidence':span(a.evidence),'finding_ids':list(a.finding_ids),'group_id':a.group_id} for a in self.actions],
            'report_assessments':[{'value':a.value,'evidence':span(a.evidence)} for a in self.report_assessments],
            'groups':[{'id':g.id,'evidence':span(g.evidence),'exact':g.cardinality.exact,'minimum':g.cardinality.minimum,'assignment':g.assignment,'members':[m.id for m in g.members]} for g in self.groups],
            'obligations':[{'id':o.id,'scope_id':o.coverage.scope.id,'coverage_mode':o.coverage.mode,'rule_id':o.rule_id,'rule_version':o.rule_version,'action':o.action,'milestone':o.milestone,'recommendation':span(o.recommendation),'due_at':o.deadline.due_at.isoformat() if o.deadline.due_at else None,'deadline_basis':o.deadline.basis,'episode_status':o.episode.status,'authorizes_closure':False} for o in self.obligations],
            'issues':list(self.issues),'completeness':self.completeness,'authorizes_closure':False}


def _clauses(text):
    # Split sentences and semicolons without splitting decimal measurements.
    # Known section headings are metadata, never silently remove source content.
    for m in re.finditer(r'[^\n;]+?(?:(?<!\d)\.(?=\s|$)|(?<=\d)\.(?=\s|$)|[!?](?=\s|$)|(?=[;\n])|$)',text):
        a,b=m.span()
        while b>a and text[b-1] in '.! \t\r': b-=1
        while a<b and text[a].isspace(): a+=1
        heading=re.match(r'(?:Findings|Impression|Conclusion|소견|결론|Corrected report revision\s+\w+|정정 보고서\s*\w+판)\s*:\s*',text[a:b],re.I)
        if heading: a+=heading.end()
        if a<b:
            # Explicit coordinated breast descriptions and an action after a
            # measured description can occupy one sentence. Splitting retains
            # absolute offsets; no normalized/constructed text becomes evidence.
            cuts=[a]
            for link in re.finditer(r'\s+(?:and|및|그리고)\s+(?=(?:left|right|좌측|우측)\s+(?:breast|유방))',text[a:b],re.I):
                if _search(r'breast|유방',text[a:a+link.start()]) and _search(_TARGET,text[a:a+link.start()]):
                    cuts.append(a+link.end())
            cuts.append(b)
            for lo,hi in zip(cuts,cuts[1:]):
                part=text[lo:hi]
                am=_search(_ACTION,part)
                if am and _search(r'breast|유방',part[:am.start()]) and _search(r'[0-9]\s*(?:mm|cm)\b',part[:am.start()]):
                    comma=part.rfind(',',0,am.start())
                    boundary=lo+(comma if comma>=0 else am.start())
                    yield lo,boundary
                    nxt=boundary+1 if comma>=0 else boundary
                    while nxt<hi and text[nxt].isspace():nxt+=1
                    yield nxt,hi
                else:yield lo,hi


def _laterality(text):
    left=bool(_search(r'\bleft\b|좌측|왼쪽',text));right=bool(_search(r'\bright\b|우측|오른쪽',text))
    if left and right: return 'conflicting'
    if _search(r'\bbilateral\b|양측',text): return 'bilateral'
    return 'left' if left else 'right' if right else 'unknown'


def _assertion(text,side):
    if side=='conflicting': return 'conflicting'
    # Negation about another anatomical structure is not mass negation.
    target_context=re.split(r',\s*(?=no\s+axillary|액와)',text,flags=re.I)[0]
    if _search(r'배제(?:할\s*수\s*없|하지\s*못)|cannot exclude|not excluded',target_context): return 'uncertain'
    target_context=re.sub(r'\bno\s+(?:(?:significant|interval)\s+)*(?:change|growth|increase)\b|(?:크기\s*)?(?:변화|증가)\s*없(?:음|습니다)?','',target_context,flags=re.I)
    if _search(r'\bno\b|\babsent\b|not (?:seen|identified)|없(?:음|습니다)|관찰되지',target_context): return 'absent'
    if _search(r'\bhistor(?:y|ical)\b|\bprevious\b|과거|이전',text): return 'historical'
    if _search(r'\bpossible\b|\buncertain\b|cannot exclude|가능성|불확실',text): return 'uncertain'
    if _search(r'\bif\b|경우|다면|되면',text): return 'conditional'
    return 'present'


def _action_assertion(text,context):
    return action_assertion(text,context)


class WrappedReportExtraction(ReportExtraction):
    def to_dict(self):
        return {**super().to_dict(),'profile':VERSION+'.t16-softwrap.v1'}


def _soft_action_wraps(text):
    """Derived same-length search view; never cross blank lines or headings."""
    chars=list(text)
    for m in re.finditer('\n',text):
        before=text[text.rfind('\n',0,m.start())+1:m.start()]
        after=text[m.end():text.find('\n',m.end()) if '\n' in text[m.end():] else len(text)]
        if not (0<len(before)<=300 and 0<len(after)<=300 and _search(_ACTION,before)):continue
        tail=r'(?:\b(?:of|for|is|was|are|were|not|biopsy|sampling)|(?:생검|조직검사)(?:을|를)?)\s*$'
        head=r'^\s*(?:mass\b|lesion\b|not\b|recommended\b|(?:is|was)\b|권고|권장|시행|하지)'
        if _search(tail,before) and _search(head,after):chars[m.start()]=' '
    return ''.join(chars)


def extract_report(revision: DocumentRevision, *, join_wrapped_actions=False) -> ReportExtraction:
    """Bounded offline extraction; unknown text remains in the source, not complete.

    Only unconditional source sampling recommendations produce inactive R018
    draft instances. Conditional and historical statements stay action facts.
    """
    _require(isinstance(revision,DocumentRevision) and type(join_wrapped_actions) is bool)
    profile_version=VERSION+'.t16-softwrap.v1' if join_wrapped_actions else VERSION
    view=NormalizedView(revision.original_text);text=_soft_action_wraps(view.text) if join_wrapped_actions else view.text
    def span(a,b):
        start,end=view.interval(a,b)
        return EvidenceSpan(revision,start,end,revision.original_text[start:end])
    findings=[];actions=[];groups=[];obligations=[];assessments=[]
    issues=['Document completeness and biological mention equivalence are not established.']
    clauses=list(_clauses(text)); finding_clause={}; action_clauses=[]
    for n,(a,b) in enumerate(clauses):
        s=text[a:b];am=list(re.finditer(_ACTION,s,re.I));bm=list(re.finditer(_BIRADS,s,re.I))
        if am: action_clauses.append((n,a,b,am))
        has_target=bool(_search(_TARGET,s)); has_breast=bool(_search(r'\bbreast\b|유방',s))
        plural=bool(_search(r'\bmasses\b|\blesions\b|다발성|여러|복수|종괴들|병변들',s))
        # Action clauses and narrative discussion of identity are not new findings.
        descriptor=has_target and has_breast and not am
        if descriptor and plural:
            groups.append(TargetGroup(span(a,b),Cardinality(minimum=2),interpretation_version=profile_version))
        elif descriptor:
            side=_laterality(s); assertion=_assertion(s,side)
            anatomy=Anatomy('breast',side,('left stated','right stated') if side=='conflicting' else ())
            measurements=[];occupied=[]
            for m in re.finditer(r'(?<![\w.])([0-9]+(?:\.[0-9]+)?(?:\s*[x×]\s*[0-9]+(?:\.[0-9]+)?){1,2})\s*(mm|cm)\b',s,re.I):
                occupied.append(m.span())
                for number in re.findall(r'[0-9]+(?:\.[0-9]+)?',m[1]):
                    fact=Measurement(number,m[2].lower(),span(a+m.start(),a+m.end()))
                    if fact not in measurements:measurements.append(fact)
            for m in re.finditer(r'(?<![\w.])([0-9]+(?:\.[0-9]+)?)\s*(mm|cm)\b',s,re.I):
                if not any(lo<=m.start()<hi for lo,hi in occupied):
                    measurements.append(Measurement(m[1],m[2].lower(),span(a+m.start(),a+m.end())))
            measurements=tuple(measurements)
            mention=FindingMention(span(a,b),anatomy,Cardinality(exact=1),assertion,
                ('Source assertion needs reconciliation.',) if assertion in {'conflicting','uncertain'} else (),measurements,interpretation_version=profile_version)
            label=_search(_LABEL,s);clock=_search(_CLOCK,s);quadrant=_search(_QUADRANT,s)
            local_assessment=len(bm)==1 and not _search(r'overall|report.level|종합|전체',s)
            assessment=Assessment(bm[0][1].upper(),span(a+bm[0].start(),a+bm[0].end())) if local_assessment else None
            if len(bm)>1:issues.append('Multiple assessments in one finding clause remain unassigned.')
            findings.append(BreastFinding(mention,assessment,span(a+clock.start(),a+clock.end()) if clock else None,
                span(a+quadrant.start(),a+quadrant.end()) if quadrant else None,label[1].upper() if label else None))
            finding_clause[n]=len(findings)-1
        if not descriptor or plural or len(bm)>1 or (bm and _search(r'overall|report.level|종합|전체',s)):
            assessments.extend(Assessment(m[1].upper(),span(a+m.start(),a+m.end())) for m in bm)
    # Explicit authored references are assertions anchored to their own source
    # clause. Only a unique explicit document label can bind them to a mention.
    for a,b in clauses:
        s=text[a:b];refs=list(re.finditer(_REF,s,re.I));label=_search(_LABEL,s)
        matches=[i for i,f in enumerate(findings) if label and f.label==label[1].upper()]
        if refs and len(matches)==1:
            i=matches[0];f=findings[i];links=[];sources=[]
            for m in refs:
                raw=span(a+m.start(),a+m.end()).quote.rstrip('.')
                if raw!=m[0].rstrip('.'):
                    issues.append('Normalized reference differs from original; identity unresolved.');continue
                ref=SourceReference(revision.patient,raw);sources.append(ref)
                kind={'Specimen':'specimen','BodyStructure':'target','Encounter':'episode','EpisodeOfCare':'episode'}.get(ref.resource_type)
                if kind:links.append(ReferenceLink(revision.patient,kind,'source_asserted',(ref,),span(a+m.start(),a+m.start()+len(raw))))
            # One kind with contradictory referents must stay conflicting.
            combined=list(f.mention.links)+links;normalized=[]
            for kind in sorted({x.kind for x in combined}):
                selected=[x for x in combined if x.kind==kind];rr={r.reference:r for x in selected for r in x.references}
                normalized.append(ReferenceLink(revision.patient,kind,'source_asserted' if len(rr)==1 else 'conflicting',tuple(rr.values()),EvidenceSpan(revision,min(x.evidence.start for x in selected),max(x.evidence.end for x in selected),revision.original_text[min(x.evidence.start for x in selected):max(x.evidence.end for x in selected)])))
            findings[i]=replace(f,mention=replace(f.mention,links=tuple(normalized)),references=tuple(sorted(set(f.references+tuple(sources)),key=lambda r:r.reference)))
        elif refs: issues.append('Explicit reference has no unique document-local finding label; binding unresolved.')
    for n,a,b,matches in action_clauses:
        s=text[a:b];context=text[clauses[n-1][0]:a] if n else ''
        # Split independently stated actions; no invented action from a BI-RADS.
        for j,m in enumerate(matches):
            lo=a if j==0 else a+m.start();hi=b if j+1==len(matches) else a+matches[j+1].start()
            ev=span(lo,hi);st=text[lo:hi];term=m[0].lower()
            action=action_name(term)
            assertion=_action_assertion(st,context)
            if len(matches)>1 and _search(r'\bor\b|또는|혹은',s):assertion='uncertain'
            labels={x[1].upper() for x in re.finditer(_LABEL,st,re.I)}
            target=[];group=None
            unspecified=bool(_search(r'not specified|not distinguished|명시하지|구분하지',st))
            alternative=bool(_search(r'\bor\b|또는|혹은',s))
            action_side=_laterality(st)
            both=_search(r'both\s+(?:masses|lesions)|두\s*(?:종괴|병변)\s*모두|all\s+(?:masses|lesions)',st)
            if both and not unspecified and not alternative:
                candidates=[f.mention for f in findings if f.mention.assertion=='present' and f.mention.evidence.end<=view.interval(a,b)[0]]
                # Explicit 'both' is bounded to exactly two described mentions;
                # similarity, bilateral side or shared encounter never suffice.
                candidate_findings=[f for f in findings if f.mention in candidates]
                labels_present=[f.label for f in candidate_findings if f.label]
                repeated_label=len(labels_present)!=len(set(labels_present))
                repeated_text=len({f.evidence.quote for f in candidates})!=len(candidates)
                distinct_authored=bool(_search(r'two distinct|서로 다른 두',text[:a]))
                explicit=(len(candidates)==2 and not repeated_label
                          and (not repeated_text or distinct_authored)
                          and action_side!='conflicting'
                          and (action_side=='unknown' or all(f.anatomy.laterality==action_side for f in candidates)))
                group=TargetGroup(span(lo+both.start(),lo+both.end()),Cardinality(exact=2) if _search(r'both|두',both[0]) else Cardinality(minimum=2),
                    tuple(candidates) if explicit and _search(r'both|두',both[0]) else (),
                    'explicit' if explicit and _search(r'both|두',both[0]) else 'unresolved',profile_version)
                groups.append(group);target=list(group.members)
            elif labels and not alternative:
                for label in sorted(labels):
                    found=[f.mention for f in findings if f.label==label]
                    if (len(found)==1 and found[0].assertion!='absent'
                            and (action_side=='unknown' or found[0].anatomy.laterality in {action_side,'unknown'})): target.extend(found)
                    else: issues.append('Repeated or missing authored label; target assignment unresolved.')
            elif not unspecified and not alternative and assertion!='negated' and n-1 in finding_clause and n-2 not in finding_clause:
                # Immediate single finding/action syntax within a local block,
                # not a general nearest-lesion heuristic across report sections.
                f=findings[finding_clause[n-1]].mention
                if f.assertion not in {'absent','conflicting'}:target=[f]
            if not target and group is None:
                preceding=[g for g in groups if g.assignment=='unresolved' and g.evidence.end<=view.interval(a,b)[0]]
                if preceding and _search(r'these masses|종괴들|병변들',st):group=preceding[-1]
            if not target:issues.append('Action target unresolved; no coverage or closure inferred.')
            fact=ActionFact(action,assertion,ev,tuple(t.id for t in target),group.id if group else None);actions.append(fact)
            if assertion=='recommended' and action!='specialist_review':
                scope=group or (target[0] if len(target)==1 else None)
                if isinstance(scope,FindingMention) and scope.assertion!='present':
                    scope=TargetGroup(ev,Cardinality(exact=1),(scope,),interpretation_version=profile_version)
                    groups.append(scope)
                if scope is None:
                    scope=TargetGroup(ev,Cardinality(),interpretation_version=profile_version);groups.append(scope)
                coverage=CoverageRequirement(scope,'all_explicit' if isinstance(scope,FindingMention) or scope.assignment=='explicit' else 'unresolved_group')
                obligations.append(ObligationInstance(coverage,'R018',profile_version,action,'sampling_performed',ev,
                    ReferenceLink(revision.patient,'episode','unresolved',reason='Episode not verified by narrative extraction.'),
                    Deadline(None,'unresolved',None,reason='No deadline established by this extraction profile.'),
                    ('Inactive source recommendation; clinical validation and target reconciliation pending.',)))
    cls=WrappedReportExtraction if join_wrapped_actions else ReportExtraction
    return cls(revision,tuple(findings),tuple(actions),tuple(groups),tuple(obligations),tuple(assessments),tuple(dict.fromkeys(issues)))
