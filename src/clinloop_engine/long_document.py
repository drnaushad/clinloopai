"""T16 bounded synthetic document processing. No active model or clinical caller.

Byte upper bounds are conservative token estimates, not tokenizer measurements.
Full original-text reconciliation reuses T06/T14; summaries never become evidence.
"""
from dataclasses import dataclass,replace
from pathlib import Path
from bisect import bisect_right
import hashlib,json,re,time,multiprocessing
import cloudpickle
from .source_envelope import SourceEnvelope,canonical,sha,require
from .clinical_identity import DocumentRevision,EvidenceSpan,Cardinality
from .obligation_instances import TargetGroup,CoverageRequirement
from .document_sources import page_record,summary
from .breast_extraction import extract_report
from . import research_second_reader as reader
from .second_reader import _checkpoint

VERSION='clinloop.long-document.v1'
MAX_CHUNKS=128
MAX_CACHE_BYTES=2*1024*1024
PROMPT_RESERVE=len((reader.SYSTEM_PROMPT+reader.PROMPT).encode('utf8'))+512


def contract_digest():
    names=['long_document.py','breast_extraction.py','breast_semantics.py','report_text.py','safe_clinical_text.py','source_envelope.py','document_sources.py']
    return sha(b''.join(Path(__file__).with_name(n).read_bytes() for n in names)+reader.contract_digest().encode())


@dataclass(frozen=True)
class DocumentPlan:
    _payload: str
    @property
    def id(self):return sha(self._payload.encode('utf8'))
    def to_dict(self):return json.loads(self._payload)


@dataclass(frozen=True)
class DocumentResult:
    _payload: str
    extraction: object
    second_reader_instances: tuple=()
    def to_dict(self):return json.loads(self._payload)


def _source(envelope,revision):
    require(type(envelope) is SourceEnvelope and (revision is None or type(revision) is DocumentRevision))
    m=envelope.manifest();blobs=dict(envelope._blobs)
    require(m['synthetic_only'] is True and m['clinical_use_authorized'] is False and m['authorizes_closure'] is False)
    require(all(sha(v)==k for k,v in blobs.items()))
    require(len(envelope.original_bytes())==m['original']['byte_length'])
    if m.get('format') in {'html','rtf'}:
        from .safe_clinical_text import extract_safe_clinical_text
        checked=extract_safe_clinical_text(envelope.original_bytes(),m['format'])
        require(canonical(m.get('safe_text'))==canonical(checked['safe_text']))
        require(checked['safe_text']['status']=='complete')
        expected_unit={'number':1,'kind':'document-order','reconciliation':'single','extraction_complete':True}
        require(canonical(m['units'])==canonical([expected_unit]))
        native={'page':1,'blob_sha256':sha(checked['text'].encode('utf8')),'method':m['format']+'-text',
            'language':'und','parent_ids':[],'extractor_profile':checked['safe_text']['profile'],'confidence':None}
        native['id']=sha(canonical([m['source'],m['patient'],m['original']['sha256'],native]).encode('utf8'))
        originals=[rep for rep in m['representations'] if not rep.get('parent_ids')]
        require(canonical(originals)==canonical([native]))
        require(blobs[native['blob_sha256']].decode('utf8')==checked['text'])
        require(canonical(m['completeness'])==canonical({key:checked[key] for key in
            ['extraction_complete','source_document_complete','requires_representation_review','text_review_allowed']}))
        known={native['id']}
        for rep in m['representations']:
            if rep['id']==native['id']:continue
            require(rep['method'] in {'translation','normalization'} and rep['page']==1 and
                rep['parent_ids'] and all(parent in known for parent in rep['parent_ids']))
            known.add(rep['id'])
    status=m['completeness']
    require(status['extraction_complete'] is True and status['text_review_allowed'] is True and status['requires_representation_review'] is False and status['source_document_complete']=='unknown')
    if revision is not None:
        require(revision.text_status!='incomplete')
        require(m['source']==revision.patient.source.descriptor() and m['patient']==revision.patient.id)
    rows=[];page_records=[]
    require([u["number"] for u in m["units"]]==list(range(1,len(m["units"])+1)))
    for unit in m['units']:
        require(unit['extraction_complete'] is True and unit['reconciliation']!='discrepant')
        reps=[r for r in m['representations'] if r['page']==unit['number'] and r['method'] in {'pdf-text','docx-text','dicom-sr','ocr','html-text','rtf-text','utf8-text'} and not r['parent_ids']]
        if m.get('format')=='text':
            require(len(m['units'])==1 and len(reps)==1 and reps[0]['method']=='utf8-text')
            require(blobs[reps[0]['blob_sha256']]==envelope.original_bytes())
        for rep in reps:
            require((rep['method']=='utf8-text')==(m.get('format')=='text'))
            require((rep['method'] in {'html-text','rtf-text'})==(m.get('format') in {'html','rtf'}))
            require(rep['id']==sha(canonical([m['source'],m['patient'],m['original']['sha256'],{k:v for k,v in rep.items() if k!='id'}]).encode('utf8')))
        natives=[r for r in reps if r['method']!='ocr'];ocrs=[r for r in reps if r['method']=='ocr']
        require(len(natives)<=1 and len(ocrs)<=1)
        native=blobs[natives[0]['blob_sha256']].decode('utf8') if natives else None
        ocr=blobs[ocrs[0]['blob_sha256']].decode('utf8') if ocrs else None
        page_records.append(page_record(unit['number'],native,ocr,ocrs[0]['confidence'] if ocrs else None,natives[0]['method'] if natives else 'ocr'))
        nonempty=[r for r in reps if blobs[r['blob_sha256']].decode('utf8').strip()]
        require(bool(nonempty))
        selected=nonempty[0];value=blobs[selected['blob_sha256']].decode('utf8')
        require(all(blobs[r['blob_sha256']].decode('utf8')==value for r in nonempty))
        rows.append((selected,value))
    require(0<len(rows)<=20)
    recomputed=summary(page_records,'\n\n')
    require(recomputed['text_review_allowed'] is True and recomputed['requires_representation_review'] is False and recomputed['source_document_complete']=='unknown')
    sep='\n\n'
    if revision is not None and revision.original_text!='\n\n'.join(t for _,t in rows):sep='\n'
    text=sep.join(t for _,t in rows)
    require(bool(text.strip()) and len(text.encode('utf8'))<=120000)
    require(revision is None or text==revision.original_text)
    spans=[];separators=[];offset=0
    for i,(rep,value) in enumerate(rows):
        if i:
            separators.append({'start':offset,'end':offset+len(sep),'kind':'explicit_page_separator'});offset+=len(sep)
        spans.append({'representation_id':rep['id'],'page':rep['page'],'start':0,'end':len(value),'document_start':offset,'document_end':offset+len(value)})
        offset+=len(value)
    return m,text,spans,separators


def plan_document(envelope,revision=None,*,budget_bytes=5000,context_tokens=8192,output_tokens=1024):
    require(type(budget_bytes) is int and 1<=budget_bytes<=6000)
    require(type(context_tokens) is int and 1<=context_tokens<=131072 and type(output_tokens) is int and 1<=output_tokens<=4096)
    capacity=min(budget_bytes,context_tokens-output_tokens-PROMPT_RESERVE)
    require(capacity>0)
    m,text,spans,separators=_source(envelope,revision)
    prefix=[0]
    for c in text:prefix.append(prefix[-1]+len(c.encode('utf8')))
    boundaries=[i+1 for i,c in enumerate(text) if c=='\n']
    headings=[(x.start(),x.group(1)) for x in re.finditer(r'(?im)^(findings|impression|conclusion|recommendations|history|소견|결론|권고|병력)\s*:[^\n]*',text)]
    chunks=[];start=0
    while start<len(text):
        require(len(chunks)<MAX_CHUNKS)
        end=bisect_right(prefix,prefix[start]+capacity)-1
        require(end>start)
        sections=[v for v,_ in headings if start<v<=end and prefix[v]-prefix[start]>=capacity//2]
        choices=sections or [v for v in boundaries if start<v<=end]
        if end<len(text) and choices and prefix[choices[-1]]-prefix[start]>=capacity//2:end=choices[-1]
        views=[]
        for p in spans:
            lo=max(start,p['document_start']);hi=min(end,p['document_end'])
            if lo<hi:
                views.append({**p,'start':lo-p['document_start'],'end':hi-p['document_start'],'document_start':lo,'document_end':hi})
                if m.get('safe_text'):
                    views[-1]['original_byte_spans']=m['safe_text']['mapping'][lo-p['document_start']:hi-p['document_start']]
        section=next((h for a,h in reversed(headings) if a<=start),'unlabelled')
        chunk={'start':start,'end':end,'text':text[start:end],'utf8_bytes':prefix[end]-prefix[start],
            'estimated_tokens':prefix[end]-prefix[start],'section':section,'source_spans':views,
            'separator_spans':[{'start':max(start,s['start']),'end':min(end,s['end']),'kind':s['kind']} for s in separators if start<s['end'] and end>s['start']]}
        chunk['id']=sha(canonical([envelope.id,revision.id if revision else None,chunk]).encode('utf8'))
        chunks.append(chunk);start=end
    return DocumentPlan(canonical({'schema':'clinloop.long-document.plan.v1','profile':VERSION,'contract_digest':contract_digest(),
        'envelope_id':envelope.id,'revision_id':revision.id if revision else None,'source':m['source'],'patient':m['patient'],
        'source_document_complete':m['completeness']['source_document_complete'],'budget_bytes':budget_bytes,'context_tokens':context_tokens,
        'output_tokens':output_tokens,'prompt_reserve_tokens':PROMPT_RESERVE,'token_estimator':'utf8-byte-upper-bound; requires actual tokenizer qualification',
        'chunks':chunks,'coverage':{'covered_codepoints':len(text),'total_codepoints':len(text),'complete':True},
        'clinical_use_authorized':False,'authorizes_closure':False}))


def _child(connection,payload):
    try:
        # Trusted in-process callable only. No serialized API/file ingress.
        runner,chunk,checkpoint=cloudpickle.loads(payload)
        require(checkpoint is None or _checkpoint(runner)==checkpoint)
        connection.send_bytes(b'R')
        while True:
            try:
                require(checkpoint is None or _checkpoint(runner)==checkpoint)
                out=runner(chunk)
                require(checkpoint is None or _checkpoint(runner)==checkpoint)
                raw=canonical(out).encode('utf8');require(len(raw)<=256000)
                connection.send_bytes(b'O'+raw)
            except TimeoutError:connection.send_bytes(b'T')
            except Exception:connection.send_bytes(b'F');break
            try:chunk=json.loads(connection.recv_bytes(65536).decode('utf8'))
            except EOFError:break
    except Exception:
        try:connection.send_bytes(b'F')
        except (OSError,ValueError):pass
    finally:connection.close()


def _close_worker(state):
    if not state:return
    parent,child,process=state['parent'],state['child'],state['process']
    parent.close();child.close()
    if state['started']:
        if process.is_alive():process.terminate()
        process.join(timeout=1)
        if process.is_alive():process.kill();process.join()
    process.close();state.clear()


def _invoke(runner,chunk,timeout,checkpoint=None,session=None):
    # One owned worker per document; never shared across source/patient calls.
    own=session is None;state={} if own else session
    try:
        if not state:
            payload=cloudpickle.dumps((runner,chunk,checkpoint));require(len(payload)<=2*1024*1024)
            ctx=multiprocessing.get_context('spawn');parent,child=ctx.Pipe(duplex=True)
            process=ctx.Process(target=_child,args=(child,payload),daemon=True)
            state.update(parent=parent,child=child,process=process,started=False)
            process.start();state['started']=True;child.close()
            if not parent.poll(5):raise TimeoutError()
            require(parent.recv_bytes(1)==b'R')
        else:
            parent=state['parent'];raw=canonical(chunk).encode('utf8');require(len(raw)<=65536)
            parent.send_bytes(raw)
        if not parent.poll(timeout):raise TimeoutError()
        raw=parent.recv_bytes(256001)
        if raw==b'T':raise TimeoutError()
        require(raw[:1]==b'O');return json.loads(raw[1:].decode('utf8'))
    except BaseException:
        _close_worker(state);raise
    finally:
        if own:_close_worker(state)


def _verify_output(out,chunk,revision):
    require(isinstance(out,dict) and set(out)=={'done','done_reason','items','abstain'})
    require(out['done'] is True and out['done_reason']=='stop' and type(out['items']) is list and type(out['abstain']) is bool)
    wrapper=lambda _prompt,_system:{'done':True,'done_reason':'stop','text':canonical({'items':out['items'],'abstain':out['abstain']})}
    local=reader.read_instances(chunk['text'],wrapper,source=revision.patient.source,patient_id=revision.patient.local_id,
        report_id=revision.document.reference.logical_reference.split('/')[1],version=revision.version)
    require(local['available'] is True)
    if out['abstain']:
        require(not out['items']);return [],'abstained'
    require(local['verification_incomplete'] is False)
    items=[]
    for item in local['items']:
        ev=item['evidence'];span=EvidenceSpan(revision,chunk['start']+ev.start,chunk['start']+ev.end,ev.quote)
        old=item['obligation'];scope=TargetGroup(span,Cardinality(),assignment='unresolved',interpretation_version=reader.VERSION)
        obligation=replace(old,coverage=CoverageRequirement(scope,'unresolved_group'),recommendation=span)
        items.append({'_obligation':obligation,'obligation_id':obligation.id,'revision_id':revision.id,'evidence_span_id':span.id,'start':span.start,'end':span.end,'quote':span.quote,
            'action':item['action'],'category':item['category'],'target_identity':'unresolved','review_only':True})
    return items,'complete'


def process_document(envelope,revision,*,plan=None,runner=None,cache=None,max_retries=1,timeout_seconds=5):
    require(type(revision) is DocumentRevision and type(max_retries) is int and 0<=max_retries<=1)
    require(type(timeout_seconds) in {int,float} and 0<timeout_seconds<=30)
    require(runner is None or callable(runner));require(cache is None or type(cache) is dict)
    if plan is None:plan=plan_document(envelope,revision)
    require(type(plan) is DocumentPlan)
    data=plan.to_dict();expected=plan_document(envelope,revision,**{k:data[k] for k in ['budget_bytes','context_tokens','output_tokens']})
    require(plan.id==expected.id and plan._payload==expected._payload)
    if cache is not None:require(len(cache)<=128 and sum(len(canonical(v).encode('utf8')) for v in cache.values())<=MAX_CACHE_BYTES)
    checkpoint=_checkpoint(runner) if runner else None
    require(runner is None or not callable(getattr(runner,'checkpoint_identity',None)) or checkpoint is not None)
    safe_runner_input=runner is None or reader.scrub_identifiers(revision.original_text)==revision.original_text
    receipts=[];proposals=[];covered=0;calls=0;started=time.monotonic();session={}
    try:
        for chunk in data['chunks']:
            status='complete';attempts=0;hit=False;reason=None;items=[]
            key=sha(canonical([data['contract_digest'],plan.id,revision.id,chunk['id'],checkpoint]).encode('utf8'))
            if runner is not None and not safe_runner_input:
                status='abstained';reason='source_redaction_requires_verified_offset_mapping'
            elif runner is not None:
                try:
                    record=cache.get(key) if cache is not None and checkpoint is not None else None
                    if record is not None:
                        require(type(record) is dict and set(record)=={'payload','sha256'} and type(record['payload']) is str and sha(record['payload'].encode('utf8'))==record['sha256'])
                        bound=json.loads(record['payload']);require(set(bound)=={'cache_key','output'} and bound['cache_key']==key)
                        out=bound['output'];hit=True
                    else:
                        while True:
                            attempts+=1;calls+=1
                            try:out=_invoke(runner,chunk,timeout_seconds,checkpoint,session);break
                            except TimeoutError:
                                if attempts>max_retries:raise
                    require(checkpoint is None or _checkpoint(runner)==checkpoint)
                    items,status=_verify_output(out,chunk,revision)
                    if cache is not None and checkpoint is not None and not hit and status=='complete':
                        raw=canonical({'cache_key':key,'output':out});record={'payload':raw,'sha256':sha(raw.encode('utf8'))}
                        if len(canonical(record).encode('utf8'))<=MAX_CACHE_BYTES:
                            while cache and (len(cache)>=128 or sum(len(canonical(v).encode('utf8')) for v in cache.values())+len(canonical(record).encode('utf8'))>MAX_CACHE_BYTES):cache.pop(next(iter(cache)))
                            cache[key]=record
                except Exception:
                    status='failed';reason='chunk_timeout_output_identity_or_cache_requires_review'
            if status=='complete':covered+=chunk['end']-chunk['start'];proposals.extend(items)
            receipts.append({'chunk_id':chunk['id'],'start':chunk['start'],'end':chunk['end'],'status':status,'attempts':attempts,'cache_hit':hit,'reason':reason})
    finally:_close_worker(session)
    extraction=extract_report(revision,join_wrapped_actions=True)
    # Full-original T06/T14 reconciliation avoids nearest-chunk or summary identity.
    contradictory=[]
    for a in extraction.actions:
        for b in extraction.actions:
            if a.evidence.start>=b.evidence.start or a.action!=b.action:continue
            if a.finding_ids and a.finding_ids==b.finding_ids and {a.assertion,b.assertion}&{'negated','historical','cancelled'} and {a.assertion,b.assertion}&{'recommended','completed'}:
                contradictory.append([a.evidence.id,b.evidence.id])
    unique={canonical([p['evidence_span_id'],p['action'],p['category']]):p for p in proposals}
    states={r['status'] for r in receipts};status='complete' if states=={'complete'} else 'incomplete' if 'complete' in states else 'abstained' if states=={'abstained'} else 'failed'
    typed=tuple(unique[k]['_obligation'] for k in sorted(unique))
    proposals=[{k:v for k,v in unique[key].items() if k!='_obligation'} for key in sorted(unique)]
    payload={'schema':'clinloop.long-document.result.v1','profile':VERSION,'plan_id':plan.id,'envelope_id':envelope.id,'revision_id':revision.id,
        'status':status,'source_document_complete':data['source_document_complete'],
        'processed_coverage':{'covered_codepoints':covered,'total_codepoints':len(revision.original_text),'rate':covered/len(revision.original_text)},
        'chunk_receipts':receipts,'extraction':extraction.to_dict(),'second_reader_proposals':proposals,
        'contradictory_assertions':contradictory,'reconciliation_state':'requires_review' if contradictory or any('unresolved' in i.lower() for i in extraction.issues) else 'source_assertions_only',
        'source_completeness_established':False,'clinical_use_authorized':False,'authorizes_closure':False,
        'inference':{'actual_model_inference_claimed':False,'mode':'injected-unqualified-runner' if runner else 'rules-only',
            'checkpoint':checkpoint,'calls':calls,'input_byte_upper_bound':sum(c['utf8_bytes']*r['attempts'] for c,r in zip(data['chunks'],receipts)),
            'token_counts_measured':False,'latency_seconds':time.monotonic()-started}}
    payload['result_id']=sha(canonical([plan.id,extraction.to_dict(),proposals,[(r['chunk_id'],r['status']) for r in receipts],contradictory]).encode('utf8'))
    return DocumentResult(canonical(payload),extraction,typed)
