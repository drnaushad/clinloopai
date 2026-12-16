"""Inactive source-explicit context and rules-primary research composition.

No proximity, model-written identity, clinical completion, transport or activation.
Original T05 instances and T07 assessment remain authoritative.
"""
from dataclasses import dataclass, replace
import re
from . import target_intelligence as target
from .clinical_identity import ReferenceLink, SourceReference, source_instant
from .obligation_instances import Deadline
from .report_text import NormalizedView

VERSION='clinloop.adaptive-context.v2'
LABEL=r'(?P<label>[A-Z]|[0-9]{1,4}|[가-힣])'
METHOD=r'(?P<method>'+target.base._ACTION+r')'
TAIL=r'(?P<ref>(?:Encounter|EpisodeOfCare)/[A-Za-z0-9.-]{1,64});[ \t]*(?:deadline|기한)[ \t]+(?P<time>'+target._EXACT_TIME+r')\.?'
EN=re.compile(r'For[ \t]+'+METHOD+r'[ \t]+of[ \t]+(?:mass|lesion)[ \t]+'+LABEL+r':[ \t]*episode[ \t]+'+TAIL,re.I)
KO=re.compile(r'(?:종괴|병변)[ \t]+'+LABEL+r'의[ \t]+'+METHOD+r'[ \t]+메타데이터:[ \t]*에피소드[ \t]+'+TAIL,re.I)

@dataclass(frozen=True)
class AdaptiveExtraction(target.Extraction):
    def to_dict(self):
        return {**super().to_dict(),'profile':VERSION,'extraction_profile':'adaptive',
                'clinical_use_authorized':False,'authorizes_closure':False}


def _contexts(revision):
    rows={};offset=0;historical=False
    for line in revision.original_text.splitlines(keepends=True):
        value=line.rstrip('\r\n');view=NormalizedView(value)
        heading = view.text.strip()
        # Only a recognized current heading can establish a fresh section.
        if heading.endswith(':'):
            historical = not re.fullmatch(
                r'(?:findings|recommendations|impression|conclusion|context|소견|권고|결론|메타데이터)\s*:',
                heading, re.I)
        # Invalid same-target/method metadata remains a veto alongside valid
        # rows. Dropping malformed or negated companions would select evidence.
        metadata=re.search(r'\bFor\b',view.text,re.I) or '메타데이터' in view.text
        names={target.label(m[1]) for m in target.S04_LABEL.finditer(view.text)} if metadata else set()
        methods={target.base.action_name(m[0]) for m in re.finditer(target.base._ACTION,view.text,re.I)} if metadata else set()
        methods.discard(None)
        keys={(name,method) for name in names for method in methods}
        match=EN.fullmatch(view.text) or KO.fullmatch(view.text)
        ev=target.span(revision,offset,offset+len(value)) if keys else None
        positive=None
        if match and not historical:
            a,b=view.interval(*match.span('ref'));raw=value[a:b]
            if raw==match['ref']:
                try:
                    ref=SourceReference(revision.patient,raw)
                    due=source_instant(match['time'])
                    method=target.base.action_name(match['method'])
                    if method and ref.resource_type in {'Encounter','EpisodeOfCare'}:positive=((target.label(match['label']),method),ref,due)
                except ValueError:pass
        for key in keys:
            rows.setdefault(key,[]).append((positive[1],positive[2],ev) if positive and key==positive[0] else (None,None,ev))
        offset+=len(line)
    return rows


def extract_rules(revision):
    """Enrich only an explicit unique same-target, same-method source relation."""
    catalog=target.build_catalog(revision,profile='s04')
    report=target.reconcile(revision,catalog.id,profile='s04')
    contexts=_contexts(revision);labels={f.mention.id:f.label for f in report.findings}
    keys=[]
    for o in report.obligations:
        mentions=o.coverage.required_mentions
        keys.append((labels.get(mentions[0].id),o.action) if o.coverage.mode=='all_explicit' and len(mentions)==1 else None)
    obligations=[];issues=list(report.issues)
    for o,key in zip(report.obligations,keys):
        rows=contexts.get(key,[]) if key else []
        if rows:
            # A metadata record cannot choose between multiple recommendations
            # or repeated authored labels. No biological equivalence is inferred.
            unique=(keys.count(key)==1 and sum(f.label==key[0] for f in report.findings)==1)
            if not unique or len(rows)!=1 or rows[0][0] is None:
                evidence=target.span(revision,min(x[2].start for x in rows),max(x[2].end for x in rows))
                episode=ReferenceLink(revision.patient,'episode','unresolved',evidence=evidence,reason='Context multiplicity requires reconciliation')
                deadline=Deadline(None,'unresolved',None,reason='Context multiplicity requires reconciliation')
            else:
                ref,due,evidence=rows[0]
                links = [o.episode, *(link for link in o.coverage.required_mentions[0].links
                                      if link.kind == 'episode')]
                incompatible = any(
                    link.status == 'conflicting'
                    or (link.status == 'unresolved' and link.evidence is not None)
                    or (link.references and link.references != (ref,))
                    for link in links)
                # A rejected local time is evidence of uncertainty, not an absent time.
                local = NormalizedView(o.recommendation.quote).text
                local_time = re.search(r'\b(?:due|deadline|timing)\b|\bby\s+\d|기한|까지|\d{4}-\d\d-\d\dT', local, re.I)
                time_conflict = (o.deadline.due_at != due and
                                 (o.deadline.due_at is not None or local_time is not None))
                if incompatible:
                    episode=ReferenceLink(revision.patient,'episode','unresolved',evidence=evidence,reason='Conflicting explicit episode context')
                else:episode=ReferenceLink(revision.patient,'episode','source_asserted',(ref,),evidence)
                deadline=(Deadline(None,'unresolved',o.recommendation,reason='Explicit context conflict') if incompatible or time_conflict
                          else Deadline(due,'source_recommendation',evidence))
            o=replace(o,episode=episode,deadline=deadline,rule_version='adaptive-context.v2')
            issues.append('Explicit named procedure/target context; source assertion only, clinical review pending.')
        obligations.append(o)
    return AdaptiveExtraction(report.revision,report.findings,report.actions,report.groups,tuple(obligations),
        report.report_assessments,tuple(dict.fromkeys(issues)),catalog_id=report.catalog_id,
        selection_state='rules-primary',extraction_profile='adaptive')


def merge_verified(primary,supplemental,*,inference_complete):
    """Keep every primary instance; accept only reproducible source-grounded additions.

    The current verified selector is a subset of this deterministic catalogue.
    Never withhold valid rules to manufacture incremental model benefit.
    """
    target.require(isinstance(primary,AdaptiveExtraction) and isinstance(supplemental,AdaptiveExtraction)
                   and primary.extraction_profile==supplemental.extraction_profile=='adaptive'
                   and primary.revision==supplemental.revision and type(inference_complete) is bool)
    trusted=extract_rules(primary.revision);allowed={o.id:o for o in trusted.obligations}
    target.require(primary==trusted)
    result={o.id:o for o in primary.obligations};rejected=0
    for o in supplemental.obligations:
        if o.id not in allowed or o!=allowed[o.id]:rejected+=1;continue
        if inference_complete:result.setdefault(o.id,o)
    complete=inference_complete and rejected==0
    return {'report':replace(primary,obligations=tuple(result.values())),
            'rules_complete':True,'llm_complete':complete,'combined_inference_complete':complete,
            'requires_review':not complete,'rejected_supplemental':rejected,
            'incremental_instances':len(result)-len(primary.obligations),
            'clinical_use_authorized':False,'authorizes_closure':False}
