"""T08 inactive, patient-partitioned graph projection. Never a coverage engine.

Only the internal pipeline supplies T07 assessments. Serialized artifacts are
read-only evidence, never authenticated clinical decisions or publishable state.
"""
from __future__ import annotations
from dataclasses import fields
from datetime import datetime
import json
from .clinical_identity import ContractRecord, PatientIdentity
from .obligation_instances import ContractRegistry
from .coverage_context import canonical_json,digest,CoverageIssue,CoverageContext
from .model_json import strict_object

class GraphError(ValueError):
    """Non-source-bearing graph contract failure."""
    def __init__(self):super().__init__('Research graph requires reconciliation')

def require(condition: bool) -> None:
    if not condition:raise GraphError()

# Parent field -> allowed child types. These are structural roles, not proof.
FIELDS={
 'PatientIdentity':{}, 'SourceReference':{'patient':{'PatientIdentity'}},
 'DocumentIdentity':{'reference':{'SourceReference'}},
 'DocumentRevision':{'document':{'DocumentIdentity'}},
 'EvidenceSpan':{'revision':{'DocumentRevision'}}, 'Anatomy':{},'Cardinality':{},
 'Measurement':{'evidence':{'EvidenceSpan'}},
 'ReferenceLink':{'patient':{'PatientIdentity'},'references':{'SourceReference'},'evidence':{'EvidenceSpan'}},
 'FindingMention':{'evidence':{'EvidenceSpan'},'anatomy':{'Anatomy'},'cardinality':{'Cardinality'},'measurements':{'Measurement'},'links':{'ReferenceLink'}},
 'TargetGroup':{'evidence':{'EvidenceSpan'},'cardinality':{'Cardinality'},'members':{'FindingMention'}},
 'CoverageRequirement':{'scope':{'FindingMention','TargetGroup'}},
 'Deadline':{'evidence':{'EvidenceSpan'}},
 'ObligationInstance':{'coverage':{'CoverageRequirement'},'recommendation':{'EvidenceSpan'},'episode':{'ReferenceLink'},'deadline':{'Deadline'}},
 'CompletionEvidence':{'reference':{'SourceReference'},'evidence':{'EvidenceSpan'},'asserted_targets':{'FindingMention'}},
}
RESOURCE_TYPES={'Patient','DiagnosticReport','DocumentReference','Observation','BodyStructure','Procedure','Specimen','Encounter','EpisodeOfCare','ServiceRequest','Task','Communication','Appointment','CarePlan','Practitioner','PractitionerRole','Organization','Location','HealthcareService','Device'}
KINDS=set(FIELDS)|RESOURCE_TYPES|{'Source','SourceResource','Rule','Action','Milestone','Assessment','Decision','SourceFact','SourceRelationship','ActionMention'}
STATUSES={'supported','partial','unresolved','rejected','conflicting','unsupported'}
FLAGS={'inactive':True,'clinical_use_authorized':False,'authorizes_closure':False,'whole_care_pathway_complete':False}

def value(v):
    """Keep T05 records once; fields point to their unchanged T05 identities."""
    if isinstance(v,ContractRecord):return {'record_id':v.id}
    if isinstance(v,datetime):return v.isoformat()
    if isinstance(v,tuple):return [value(x) for x in v]
    if hasattr(v,'key'):return {'source_namespace':v.key}
    return v

def _gid(patient,kind,key):return 't08:'+digest(canonical_json([patient._key(),kind,key]))

def _source_references(v,path=''):
    if isinstance(v,dict):
        for key,child in sorted(v.items()):
            pointer=path+'/'+key.replace('~','~0').replace('/','~1')
            if key=='reference' and isinstance(child,str):yield pointer,child
            else:yield from _source_references(child,pointer)
    elif isinstance(v,list):
        for index,child in enumerate(v):yield from _source_references(child,path+'/'+str(index))

class _Builder:
    def __init__(self,patient):self.patient=patient;self.nodes={};self.edges={}
    def node(self,id,kind,data):
        require(kind in KINDS)
        n={'id':id,'kind':kind,'source_namespace':self.patient.namespace,'patient_identity':self.patient.id,'data':data}
        require(id not in self.nodes or self.nodes[id]==n)
        self.nodes[id]=n;return id
    def custom(self,kind,key,data):return self.node(_gid(self.patient,kind,key),kind,data)
    def edge(self,kind,participants,status='derived',provenance=None):
        ps=sorted([{'role':role,'node_id':id} for role,id in participants],key=lambda p:(p['role'],p['node_id']))
        require(len({(p['role'],p['node_id']) for p in ps})==len(ps))
        body={'kind':kind,'status':status,'participants':ps,'provenance':provenance or {}}
        id=_gid(self.patient,'relationship',body);e={'id':id,**body}
        require(id not in self.edges or self.edges[id]==e);self.edges[id]=e
    def records(self,registry):
        for r in registry.records:
            require(type(r).__name__ in FIELDS)
            self.node(r.id,type(r).__name__,{f.name:value(getattr(r,f.name)) for f in fields(r) if f.init})
        for r in registry.records:
            for f in fields(r):
                if not f.init:continue
                v=getattr(r,f.name);children=v if isinstance(v,tuple) else (v,)
                for child in children:
                    if isinstance(child,ContractRecord):self.edge('record_field',[('parent',r.id),('child',child.id)],provenance={'field':f.name})


def _task(b,o):
    rule=b.custom('Rule',[o.rule_id,o.rule_version],{'rule_id':o.rule_id,'version':o.rule_version})
    action=b.custom('Action',o.action,{'code':o.action});milestone=b.custom('Milestone',o.milestone,{'code':o.milestone})
    b.edge('task_definition',[('obligation',o.id),('rule',rule),('action',action),('milestone',milestone)])


def _binding(b,context,patient,resources,mention):
    try:
        target,facts=context.binding(mention)
        target_resource=context.require(target,patient)
        target_id=resources[(target,target_resource.get('meta',{}).get('versionId'))]
        witness=[]
        for f in facts:witness.append(b.custom('SourceFact',[f.reference.reference,f.pointer,f.resource_sha256],{'reference':f.reference.reference,'pointer':f.pointer,'value_json':f.value_json,'resource_sha256':f.resource_sha256}))
        b.edge('target_binding',[('mention',mention.id),('target',target_id)]+[('witness',x) for x in witness],'snapshot_verified',{'context_id':context.id,'meaning':'conditional_research_annotation_only'})
        return target
    except CoverageIssue:pass # failed binding is retained in T07 assessment


def _quality(o,assessment):
    # A missing timestamp cannot establish that *all* witnesses were late.
    if assessment['status']!='supported' or not o.deadline.due_at:return 'not_assessed'
    times=[]
    for d in assessment['decisions']:
        if d['status'] not in {'supported','partial'}:continue
        values=[f for f in d['facts'] if not f['pointer'] and f['reference']==d['candidate_reference']]
        if len(values)!=1:return 'timeliness_unresolved'
        r=json.loads(values[0]['value_json'])
        t=r.get('performedDateTime') or r.get('performedPeriod',{}).get('end') or r.get('issued') or r.get('executionPeriod',{}).get('end') or r.get('sent')
        if not isinstance(t,str):return 'timeliness_unresolved'
        try:parsed=datetime.fromisoformat(t.replace('Z','+00:00'))
        except ValueError:return 'timeliness_unresolved'
        if parsed.tzinfo is None:return 'timeliness_unresolved'
        times.append(parsed)
    return 'supported_late' if times and all(t>o.deadline.due_at for t in times) else 'timeliness_unresolved'


def _project(extraction,context,patient,assessments,*,as_of,issues=()):
    """Internal projection boundary, not a caller-supplied coverage API.

    Tests may exercise explicit typed deadlines here. Production has no import,
    endpoint, activation switch or path to this isolated research function.
    """
    require(isinstance(patient,PatientIdentity))
    registry=ContractRegistry();registry.add(patient)
    obligations={o.id:o for r in extraction.reports for o in r.obligations}
    require(len(assessments)==len(obligations))
    for r in extraction.reports:
        registry.add(r.revision)
        for f in r.findings:registry.add(f.mention)
        for g in r.groups:registry.add(g)
        for action in r.actions:registry.add(action.evidence)
        for o in r.obligations:registry.add(o)
    for a in assessments:
        require(a.context_id==context.id and a.as_of==as_of and a.obligation.id in obligations and a.obligation==obligations[a.obligation.id])
        require(a.obligation.patient==patient and a.status in STATUSES)
        required={m.id for m in a.obligation.coverage.required_mentions}
        require(set(a.covered_mentions)<=required and set(a.missing_mentions)==required-set(a.covered_mentions))
        require(a.status!='supported' or bool(required) and not a.missing_mentions)
        for d in a.decisions:
            require(d.source_namespace==patient.namespace and d.patient_id==patient.local_id)
            # Cross-partition rejected claims are not graph participants.
            require(d.candidate_namespace==patient.namespace and d.candidate_patient_id==patient.local_id)
            for span in d.supporting_evidence:registry.add(span)
    b=_Builder(patient);b.records(registry)
    source=b.custom('Source',[context.source.institution,context.source.source],{'institution':context.source.institution,'source':context.source.source,'trust':'out_of_band_configuration_not_feed_authentication'})
    b.edge('namespace',[('source',source),('patient',patient.id)])
    resources={}
    for r in context.resources():
        ref=r['resourceType']+'/'+r['id'];ver=r.get('meta',{}).get('versionId')
        id=b.custom(r['resourceType'] if r['resourceType'] in RESOURCE_TYPES else 'SourceResource',[ref,ver],{'reference':ref,'version':ver,'resource':r,'relationship_state':'source_asserted'})
        resources[(ref,ver)]=id
    # Full supplied canonical source copies are kept separately from normalized
    # resources. No original HTTP/PDF bytes or completeness claim is made.
    raw=[json.loads(s) for s in sorted(set(context.original_resources))]
    for r in raw:b.custom('SourceResource',['original',r],{'original_resource':r,'relationship_state':'source_asserted'})
    for relationship in extraction.relationships:
        b.custom('SourceRelationship',[relationship.origin.reference,relationship.pointer,relationship.target.reference],{'origin':relationship.origin.reference,'target':relationship.target.reference,'pointer':relationship.pointer,'status':relationship.status,'reason':relationship.reason})
    bylogical={}
    for (ref,ver),id in resources.items():bylogical.setdefault(ref,[]).append((ver,id))
    for resource in context.resources():
        logical=resource['resourceType']+'/'+resource['id'];version=resource.get('meta',{}).get('versionId')
        origin=resources[(logical,version)]
        for pointer,reference in _source_references(resource):
            parts=reference.split('/_history/');targets=[id for ver,id in bylogical.get(parts[0],()) if len(parts)==1 or ver==parts[1]]
            claim=b.custom('SourceRelationship',['resource_reference',logical,version,pointer,reference],{'origin':logical,'origin_version':version,'target':reference,'pointer':pointer,'status':'source_asserted' if len(targets)==1 else 'unresolved','reason':'' if len(targets)==1 else 'referent_unavailable_or_revision_ambiguous'})
            if len(targets)==1:b.edge('source_assertion',[('origin',origin),('claim',claim),('target',targets[0])],'source_asserted',{'pointer':pointer,'context_id':context.id})
    for report in extraction.reports:
        for action in report.actions:
            id=b.custom('ActionMention',[action.evidence.id,action.action,action.assertion],{'action':action.action,'assertion':action.assertion,'evidence_id':action.evidence.id,'finding_ids':list(action.finding_ids),'group_id':action.group_id})
            participants=[('action_mention',id),('evidence',action.evidence.id)]+[('finding',x) for x in action.finding_ids]
            if action.group_id:participants.append(('group',action.group_id))
            b.edge('extracted_action',participants,'derived',{'profile':'breast-text-draft.v1'})
        for finding in report.findings:
            _binding(b,context,patient,resources,finding.mention)
    rows=[]
    for a in sorted(assessments,key=lambda a:a.obligation.id):
        o=a.obligation;assessment=a.to_dict();required=sorted(m.id for m in o.coverage.required_mentions)
        deadline={f.name:value(getattr(o.deadline,f.name)) for f in fields(o.deadline) if f.init}
        quality=_quality(o,assessment)
        row={'obligation_id':o.id,'finding_ids':required,'rule_id':o.rule_id,'rule_version':o.rule_version,'source_namespace':patient.namespace,'patient_id':patient.local_id,'patient_identity':patient.id,'report_revision':o.recommendation.revision.id,'required_action':o.action,'required_milestone':o.milestone,'required_mentions':required,'covered_mentions':list(a.covered_mentions),'missing_mentions':list(a.missing_mentions),'status':a.status,'reasons':list(a.reasons),'deadline':deadline,'assessment':assessment,'quality_state':quality,'clinical_state':'inactive_research','authorizes_closure':False}
        rows.append(row)
        aid=b.custom('Assessment',[context.id,o.id,as_of.isoformat()],{'row':row,'context_id':context.id})
        _task(b,o)
        participants=[('assessment',aid),('obligation',o.id)]+[('required',m) for m in required]+[('covered',m) for m in a.covered_mentions]+[('missing',m) for m in a.missing_mentions]
        for d in assessment['decisions']:
            did=b.custom('Decision',[context.id,o.id,d['candidate_id']],d)
            participants.append(('decision',did))
            facts=[]
            for f in d['facts']:facts.append(b.custom('SourceFact',[f['reference'],f['pointer'],f['resource_sha256']],f))
            b.edge('candidate_witness',[('decision',did)]+[('witness',x) for x in sorted(set(facts))],d['status'],{'context_id':context.id})
        b.edge('milestone_coverage',participants,a.status,{'context_id':context.id,'as_of':as_of.isoformat(),'authority':'T07_only_not_clinical_closure'})
    data={'schema':'clinloop.research.snapshot.v1','source_namespace':patient.namespace,'patient_id':patient.local_id,'patient_identity':patient.id,'context_id':context.id,'as_of':as_of.isoformat(),**FLAGS,'graph':{'nodes':[b.nodes[k] for k in sorted(b.nodes)],'relationships':[b.edges[k] for k in sorted(b.edges)]},'detector':{'schema':'clinloop.research.detector.v1','rows':rows},'browser':{'schema':'clinloop.research.browser.v1','rows':rows},'extraction':extraction.to_dict(),'issues':sorted(set(issues))}
    data['snapshot_id']=digest(canonical_json(data));validate_graph(data);return data


def _typed_records(nodes, data):
    """Reconstruct static T05 types to verify identity, roles and cardinality.

    A descriptor read from an artifact is used only for structural checking; it
    does not configure any connector or establish institutional authenticity.
    """
    from .clinical_contract_codec import _types
    from .source_identity import SourceIdentity
    source_nodes=[n for n in nodes.values() if n['kind']=='Source']
    require(len(source_nodes)==1)
    descriptor=source_nodes[0]['data']
    source=SourceIdentity(descriptor['institution'],descriptor['source'])
    require(source.key==data['source_namespace'])
    memo={};visiting=set()
    def record(id,depth=0):
        require(depth<=32 and id in nodes and id not in visiting)
        if id in memo:return memo[id]
        node=nodes[id];cls=_types().get(node['kind']);require(cls is not None)
        expected={f.name for f in fields(cls) if f.init};require(set(node['data'])==expected)
        visiting.add(id)
        def decode(v):
            if type(v) is dict:
                if set(v)=={'record_id'}:return record(v['record_id'],depth+1)
                require(v=={'source_namespace':source.key});return source
            if type(v) is list:return tuple(decode(x) for x in v)
            return v
        kwargs={k:decode(v) for k,v in node['data'].items()}
        if node['kind']=='Deadline' and kwargs['due_at'] is not None:kwargs['due_at']=datetime.fromisoformat(kwargs['due_at'])
        result=cls(**kwargs);require(result.id==id)
        if getattr(result,'patient',None) is not None:require(result.patient.id==data['patient_identity'])
        visiting.remove(id);memo[id]=result;return result
    for n in nodes.values():
        if n['kind'] in FIELDS:record(n['id'])
    patient=PatientIdentity(source,data['patient_id']);require(patient.id==data['patient_identity'] and patient.id in memo)
    registry=ContractRegistry()
    for r in memo.values():
        if type(r).__name__ in {'DocumentRevision','ObligationInstance'}:registry.add(r)
    expected_links=set()
    for id,r in memo.items():
        for f in fields(r):
            if not f.init:continue
            v=getattr(r,f.name)
            for child in v if type(v) is tuple else (v,):
                if isinstance(child,ContractRecord):expected_links.add((id,f.name,child.id))
    return memo,expected_links


def _check_projection(data,typed,nodes,edges,patient,resources):
    """Rebuild structural links only. Never decide coverage on read."""
    ctx=CoverageContext.from_fhir({'resourceType':'Bundle','type':'collection',
        'entry':[{'resource':r} for r in resources.values()]},patient.source)
    require(ctx.id==data['context_id'])
    b=_Builder(patient)
    source=b.custom('Source',[patient.source.institution,patient.source.source],
        {'institution':patient.source.institution,'source':patient.source.source,
         'trust':'out_of_band_configuration_not_feed_authentication'})
    b.edge('namespace',[('source',source),('patient',patient.id)])
    ids={}
    require(data['extraction']['authorizes_closure'] is False)
    for rel in data['extraction']['relationships']:
        require(rel['source_namespace']==patient.namespace and rel['patient_id']==patient.local_id)
        b.custom('SourceRelationship',[rel['origin'],rel['pointer'],rel['target']],
                 {k:rel[k] for k in ('origin','pointer','target','status','reason')})
    require({k for k,n in nodes.items() if n['kind']=='SourceRelationship' and 'origin_version' not in n['data']}
            =={k for k,n in b.nodes.items() if n['kind']=='SourceRelationship'})
    for (ref,version),resource in resources.items():
        kind=resource['resourceType']
        ids[ref,version]=b.custom(kind if kind in RESOURCE_TYPES else 'SourceResource',
            [ref,version],{'reference':ref,'version':version,'resource':resource,'relationship_state':'source_asserted'})
    def span(s):
        return {'start':s.start,'end':s.end,'quote':s.quote,'revision_id':s.revision.id}
    seen=set()
    bindings={}
    for report in data['extraction']['reports']:
        revision=typed[report['revision_id']]
        require(report['original_text']==revision.original_text and report['authorizes_closure'] is False)
        require(report['patient_id']==patient.local_id and report['source_namespace']==patient.namespace)
        for item in report['findings']+report['groups']+report['obligations']:
            require(item['id'] not in seen)
            seen.add(item['id'])
        for f in report['findings']:
            m=typed[f['id']]
            require(m.evidence.revision==revision and f['evidence']==span(m.evidence))
            require(f['assertion']==m.assertion and f['laterality']==m.anatomy.laterality)
            require(f['measurements']==[{'value':v.value,'unit':v.unit,'evidence':span(v.evidence)} for v in m.measurements])
            bindings[m.id]=_binding(b,ctx,patient,ids,m)
        for g in report['groups']:
            group=typed[g['id']]
            require(group.evidence.revision==revision and g['evidence']==span(group.evidence))
            require(g['members']==[m.id for m in group.members] and g['assignment']==group.assignment)
            require((g['minimum'],g['exact'])==(group.cardinality.minimum,group.cardinality.exact))
        for item in report['obligations']:
            o=typed[item['id']]
            require(o.recommendation.revision==revision and item['recommendation']==span(o.recommendation))
            require(all(item[k]==getattr(o,k) for k in ('rule_id','rule_version','action','milestone')))
            require(item['scope_id']==o.coverage.scope.id and item['coverage_mode']==o.coverage.mode)
            require(item['deadline_basis']==o.deadline.basis and item['episode_status']==o.episode.status)
            require(item['due_at']==(o.deadline.due_at.isoformat() if o.deadline.due_at else None))
            require(item['authorizes_closure'] is False)
            _task(b,o)
    require(seen=={k for k,n in nodes.items() if n['kind'] in {'FindingMention','TargetGroup','ObligationInstance'}})
    require(all(nodes[k]==v for k,v in b.nodes.items()))
    require(b.edges=={e['id']:e for e in edges if e['kind'] in {'namespace','task_definition','target_binding'}})
    return bindings


def _check_decisions(row,o,spans,bindings):
    from .coverage_context import target_refs,refs
    from .clinical_identity import SourceReference
    from .obligation_instances import CompletionEvidence
    a=row['assessment']
    require(a['patient_id']==o.patient.local_id and a['source_namespace']==o.patient.namespace)
    require(row['quality_state']==_quality(o,a))
    required=set(row['required_mentions'])
    covered=set()
    conflict=False
    for d in a['decisions']:
        require(d['candidate_patient_id']==d['patient_id']==o.patient.local_id)
        require(d['candidate_namespace']==d['source_namespace']==o.patient.namespace)
        require(d['required_action']==o.action and d['required_milestone']==o.milestone)
        rec,proof=d['supporting_evidence']
        require(rec==a['recommendation'])
        s=spans[proof['revision_id'],proof['start'],proof['end'],proof['quote']]
        require(proof['document']==s.revision.document.reference.reference and proof['version']==s.revision.version)
        conflict |= d['status']=='conflicting'
        if d['status'] not in {'supported','partial'}:
            require(not d['covered_mentions'])
            continue
        facts={f['reference']:f for f in d['facts'] if not f['pointer']}
        event=json.loads(facts[d['candidate_reference']]['value_json'])
        candidate=CompletionEvidence(SourceReference(o.patient,d['candidate_reference']),s,o.milestone)
        require(candidate.id==d['candidate_id'])
        if o.milestone=='sampling_performed':
            require(event['resourceType']=='Procedure' and event.get('status')=='completed')
            require(proof['document'] in {ref.split('/_history/')[0] for ref in refs(event.get('report'))})
        for ev in (rec,proof):require(ev['document']+'/_history/'+ev['version'] in facts)
        actual={t.split('/_history/')[0] for t in target_refs(event)}
        matched={m for m in required if bindings[m] in actual}
        require(matched and sorted(matched)==d['covered_mentions'])
        require((d['status']=='supported')==(matched==required))
        covered.update(matched)
    if conflict and covered:require(row['status']=='conflicting' and not row['covered_mentions'])
    else:
        require(sorted(covered)==row['covered_mentions'])
        if covered:require(row['status']==('supported' if covered==required else 'partial'))
        else:require(row['status'] not in {'supported','partial'})


def validate_graph(data: dict) -> None:
    """Validate read-only graph consistency, never establish clinical truth."""
    try:
        require(data['schema']=='clinloop.research.snapshot.v1')
        for k,v in FLAGS.items():require(data[k] is v)
        body={k:v for k,v in data.items() if k!='snapshot_id'}
        require(data['snapshot_id']==digest(canonical_json(body)))
        nodes={n['id']:n for n in data['graph']['nodes']};edges=data['graph']['relationships']
        require(len(nodes)==len(data['graph']['nodes']) and len({e['id'] for e in edges})==len(edges))
        for n in nodes.values():
            require(n['kind'] in KINDS and n['source_namespace']==data['source_namespace'] and n['patient_identity']==data['patient_identity'])
        typed,expected_links=_typed_records(nodes,data)
        resource_index={}
        for n in nodes.values():
            resource=n['data'].get('resource')
            if resource is not None:
                reference=resource['resourceType']+'/'+resource['id']
                version=resource.get('meta',{}).get('versionId')
                require(n['data']['reference']==reference and n['data']['version']==version)
                resource_index[(reference,version)]=resource
        for n in nodes.values():
            if n['kind']!='SourceFact':continue
            fact=n['data'];reference=fact['reference'];parts=reference.split('/_history/')
            require(len(parts)==2 and (parts[0],parts[1]) in resource_index)
            resource=resource_index[(parts[0],parts[1])]
            require(digest(canonical_json(resource))==fact['resource_sha256'])
            source_value=resource
            pointer=fact['pointer']
            for part in pointer.strip('/').split('/') if pointer else []:
                part=part.replace('~1','/').replace('~0','~')
                source_value=source_value[int(part)] if isinstance(source_value,list) else source_value[part]
            require(canonical_json(source_value)==fact['value_json'])
        # Every applicable raw reference and extracted action has exactly one
        # projection, including unresolved claims without invented referents.
        patient=typed[data['patient_identity']]
        bindings=_check_projection(data,typed,nodes,edges,patient,resource_index)
        refnodes={}
        for n in nodes.values():
            if 'resource' in n['data']:refnodes.setdefault(n['data']['reference'],[]).append(n)
        expected_assertions=set()
        for origin in nodes.values():
            resource=origin['data'].get('resource')
            if resource is None:continue
            logical=origin['data']['reference'];version=origin['data']['version']
            for pointer,reference in _source_references(resource):
                parts=reference.split('/_history/');targets=[n for n in refnodes.get(parts[0],()) if len(parts)==1 or n['data']['version']==parts[1]]
                claim_id=_gid(patient,'SourceRelationship',['resource_reference',logical,version,pointer,reference])
                expected_claim={'origin':logical,'origin_version':version,'target':reference,'pointer':pointer,'status':'source_asserted' if len(targets)==1 else 'unresolved','reason':'' if len(targets)==1 else 'referent_unavailable_or_revision_ambiguous'}
                require(claim_id in nodes and nodes[claim_id]['data']==expected_claim)
                if len(targets)==1:expected_assertions.add((origin['id'],claim_id,targets[0]['id']))
        actual_assertions=set()
        for edge in edges:
            if edge['kind']=='source_assertion':
                roles={p['role']:p['node_id'] for p in edge['participants']}
                actual_assertions.add((roles.get('origin'),roles.get('claim'),roles.get('target')))
        require(actual_assertions==expected_assertions and sum(e['kind']=='source_assertion' for e in edges)==len(expected_assertions))
        spans={(r.revision.id,r.start,r.end,r.quote):r for r in typed.values() if type(r).__name__=='EvidenceSpan'}
        expected_actions={}
        for report in data['extraction']['reports']:
            for action in report['actions']:
                ev=action['evidence'];span=spans[(ev['revision_id'],ev['start'],ev['end'],ev['quote'])]
                id=_gid(patient,'ActionMention',[span.id,action['action'],action['assertion']])
                expected_actions[id]={'action':action['action'],'assertion':action['assertion'],'evidence_id':span.id,'finding_ids':action['finding_ids'],'group_id':action['group_id']}
        actual_actions={n['id']:n['data'] for n in nodes.values() if n['kind']=='ActionMention'}
        require(actual_actions==expected_actions)
        action_edges=[e for e in edges if e['kind']=='extracted_action']
        require(len(action_edges)==len(expected_actions))
        require({p['node_id'] for e in action_edges for p in e['participants'] if p['role']=='action_mention'}==set(expected_actions))
        actual_links=set();coverage_edges=[];candidate_edges=[];task_edges=[]
        def kinds(e,role,allowed,count=None):
            found=[p['node_id'] for p in e['participants'] if p['role']==role]
            require(all(nodes[x]['kind'] in allowed for x in found))
            if count is not None:require(len(found)==count)
            return found
        for e in edges:
            require(e['id']==_gid(patient,'relationship',{k:v for k,v in e.items() if k!='id'}))
            require(all(p['node_id'] in nodes for p in e['participants']))
            require(len({(p['role'],p['node_id']) for p in e['participants']})==len(e['participants']))
            kind=e['kind']
            if kind=='record_field':
                parent=kinds(e,'parent',set(FIELDS),1)[0];child=kinds(e,'child',set(FIELDS),1)[0];field=e['provenance']['field']
                require(nodes[child]['kind'] in FIELDS[nodes[parent]['kind']].get(field,set()))
                raw=nodes[parent]['data'][field];values=raw if isinstance(raw,list) else [raw]
                require({'record_id':child} in values and len(e['participants'])==2)
                actual_links.add((parent,field,child))
            elif kind=='namespace':
                kinds(e,'source',{'Source'},1);kinds(e,'patient',{'PatientIdentity'},1);require(len(e['participants'])==2)
            elif kind=='task_definition':
                task_edges.append(e)
                for role,typ in [('obligation','ObligationInstance'),('rule','Rule'),('action','Action'),('milestone','Milestone')]:kinds(e,role,{typ},1)
                require(len(e['participants'])==4)
            elif kind=='source_assertion':
                origin=kinds(e,'origin',RESOURCE_TYPES|{'SourceResource'},1)[0];target=kinds(e,'target',RESOURCE_TYPES|{'SourceResource'},1)[0];claim_id=kinds(e,'claim',{'SourceRelationship'},1)[0]
                require(len(e['participants'])==3 and e['status']=='source_asserted' and e['provenance']['context_id']==data['context_id'])
                claim=nodes[claim_id]['data'];require(claim['pointer']==e['provenance']['pointer'] and claim['status']=='source_asserted')
                require(nodes[origin]['data']['reference']==claim['origin'] and nodes[origin]['data']['version']==claim['origin_version'])
                parts=claim['target'].split('/_history/');require(nodes[target]['data']['reference']==parts[0])
                if len(parts)==2:require(nodes[target]['data']['version']==parts[1])
                raw=nodes[origin]['data']['resource']
                for part in claim['pointer'].strip('/').split('/'):
                    part=part.replace('~1','/').replace('~0','~');raw=raw[int(part)] if isinstance(raw,list) else raw[part]
                require(raw==claim['target'])
            elif kind=='extracted_action':
                aid=kinds(e,'action_mention',{'ActionMention'},1)[0];evidence=kinds(e,'evidence',{'EvidenceSpan'},1)[0]
                require(nodes[aid]['data']['evidence_id']==evidence and e['status']=='derived')
                require(sorted(kinds(e,'finding',{'FindingMention'}))==sorted(nodes[aid]['data']['finding_ids']))
                group=kinds(e,'group',{'TargetGroup'});require(group==([nodes[aid]['data']['group_id']] if nodes[aid]['data']['group_id'] else []))
                require({p['role'] for p in e['participants']}<={'action_mention','evidence','finding','group'})
            elif kind=='target_binding':
                kinds(e,'mention',{'FindingMention'},1);kinds(e,'target',{'BodyStructure'},1);require(kinds(e,'witness',{'SourceFact'}))
                require(e['status']=='snapshot_verified' and e['provenance']['context_id']==data['context_id'])
                require({p['role'] for p in e['participants']}=={'mention','target','witness'})
            elif kind=='candidate_witness':
                require(e['provenance']=={'context_id':data['context_id']})
                candidate_edges.append(e)
                kinds(e,'decision',{'Decision'},1);kinds(e,'witness',{'SourceFact'})
                require({p['role'] for p in e['participants']}<={'decision','witness'} and e['status'] in STATUSES)
            elif kind=='milestone_coverage':
                require(e['provenance']=={'context_id':data['context_id'],'as_of':data['as_of'],'authority':'T07_only_not_clinical_closure'})
                coverage_edges.append(e)
                aid=kinds(e,'assessment',{'Assessment'},1)[0];oid=kinds(e,'obligation',{'ObligationInstance'},1)[0];row=nodes[aid]['data']['row']
                for role,field in [('required','required_mentions'),('covered','covered_mentions'),('missing','missing_mentions')]:require(sorted(kinds(e,role,{'FindingMention'}))==sorted(row[field]))
                kinds(e,'decision',{'Decision'});require(row['obligation_id']==oid and e['status']==row['status'] and e['provenance']['context_id']==data['context_id'])
                require({p['role'] for p in e['participants']}<={'assessment','obligation','required','covered','missing','decision'})
            else:raise GraphError()
        require(actual_links==expected_links)
        require(data['detector']['schema']=='clinloop.research.detector.v1' and data['browser']['schema']=='clinloop.research.browser.v1')
        rows=data['detector']['rows'];require(rows==data['browser']['rows'])
        graphrows=[n['data']['row'] for n in nodes.values() if n['kind']=='Assessment']
        require(sorted(rows,key=lambda r:r['obligation_id'])==sorted(graphrows,key=lambda r:r['obligation_id']))
        require(len({r['obligation_id'] for r in rows})==len(rows))
        require({n['id'] for n in nodes.values() if n['kind']=='ObligationInstance'}=={r['obligation_id'] for r in rows})
        require(len(coverage_edges)==len(rows) and len(task_edges)==len(rows))
        coverage_index={};candidate_index={}
        for edge in coverage_edges:
            oid=next(p['node_id'] for p in edge['participants'] if p['role']=='obligation')
            require(oid not in coverage_index);coverage_index[oid]=edge
        for edge in candidate_edges:
            did=next(p['node_id'] for p in edge['participants'] if p['role']=='decision')
            require(did not in candidate_index);candidate_index[did]=edge
        decisions_seen=set()
        for r in rows:
            typed_o=typed[r['obligation_id']]
            require(all(r[k]==data[k] for k in ('patient_id','source_namespace','patient_identity')))
            _check_decisions(r,typed_o,spans,bindings)
            require(r['required_mentions']==sorted(m.id for m in typed_o.coverage.required_mentions) and r['finding_ids']==r['required_mentions'])
            require(r['obligation_id'] in coverage_index)
            linked=coverage_index[r['obligation_id']]
            graph_decisions=[nodes[p['node_id']] for p in linked['participants'] if p['role']=='decision']
            require(sorted((n['data'] for n in graph_decisions),key=canonical_json)==sorted(r['assessment']['decisions'],key=canonical_json))
            for n in graph_decisions:
                decisions_seen.add(n['id'])
                require(n['id'] in candidate_index)
                witnesses=candidate_index[n['id']]
                require(witnesses['status']==n['data']['status'])
                graphfacts=[nodes[p['node_id']]['data'] for p in witnesses['participants'] if p['role']=='witness']
                require(sorted(graphfacts,key=canonical_json)==sorted(n['data']['facts'],key=canonical_json))
            a=r['assessment'];o=nodes[r['obligation_id']]['data'];require(r['status'] in STATUSES and r['clinical_state']=='inactive_research' and r['authorizes_closure'] is False)
            for k in ('obligation_id','status','covered_mentions','missing_mentions','required_action','required_milestone','reasons'):require(r[k]==a[k])
            require(r['required_action']==o['action'] and r['required_milestone']==o['milestone'] and r['rule_id']==o['rule_id'] and r['rule_version']==o['rule_version'])
            require(r['deadline']==nodes[o['deadline']['record_id']]['data'])
            span=nodes[o['recommendation']['record_id']]['data'];require(r['report_revision']==span['revision']['record_id'])
            require(a['context_id']==data['context_id'] and a['as_of']==data['as_of'])
            evidence=typed_o.recommendation
            expected_span={'revision_id':evidence.revision.id,'document':evidence.revision.document.reference.reference,'version':evidence.revision.version,'start':evidence.start,'end':evidence.end,'quote':evidence.quote}
            require(a['recommendation']==expected_span)
            require(a['deadline']==(typed_o.deadline.due_at.isoformat() if typed_o.deadline.due_at else None) and a['deadline_basis']==typed_o.deadline.basis)
            require(set(r['covered_mentions'])<=set(r['required_mentions']) and set(r['missing_mentions'])==set(r['required_mentions'])-set(r['covered_mentions']))
            require(r['status']!='supported' or bool(r['required_mentions']) and not r['missing_mentions'])
            for flag in ('authorizes_closure','whole_care_pathway_complete','clinical_use_authorized'):require(a[flag] is False)
        require(decisions_seen=={n['id'] for n in nodes.values() if n['kind']=='Decision'} and len(candidate_edges)==len(decisions_seen))
    except (IndexError,KeyError,TypeError,ValueError,AttributeError,RecursionError,OverflowError):raise GraphError() from None


def read_snapshot(payload: str) -> dict:
    """Strict data-only round trip. Result cannot be published to a session."""
    try:
        require(isinstance(payload,str) and len(payload.encode('utf-8'))<=20000000)
        data=strict_object(payload);validate_graph(data);return data
    except (ValueError,TypeError,RecursionError):raise GraphError() from None
