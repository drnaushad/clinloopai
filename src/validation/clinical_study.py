"""T21 offline, synthetic study preparation. Never enrollment or clinical authority.

T12/T13 scorers and frozen labels are unchanged. Declared identities, site/time
metadata, execution labels and hashes cannot authenticate independent clinicians,
external sealing, inference provenance, institutional approvals or clinical truth.
"""
from copy import deepcopy
from datetime import datetime, timezone
import math
import re
from functools import wraps
from scipy.stats import beta
from . import reference_integrity as integrity
from . import instance_accuracy as scorer

ARMS=('rules-only','llm-only','hybrid','graph-verified')
ERROR='Study preparation requires independent review'

def require(ok):
    if not ok:raise ValueError(ERROR)

def controlled(function):
    @wraps(function)
    def run(*args,**kwargs):
        try:return function(*args,**kwargs)
        except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError):
            raise ValueError(ERROR) from None
    return run

def keys(value,wanted):require(type(value) is dict and set(value)==set(wanted))

def instant(value):
    try:
        require(type(value) is str)
        result=datetime.fromisoformat(value.replace('Z','+00:00'))
        require(result.tzinfo is not None and result.utcoffset() is not None)
        return result.astimezone(timezone.utc)
    except (ValueError,TypeError,OverflowError):raise ValueError(ERROR) from None

def _case(packet,case_id):
    integrity.freeze_reference(packet)
    matches=[c for c in packet['cases'] if c['id']==case_id]
    require(len(matches)==1);return matches[0]

@controlled
def blinded_packet(packet,case_id,reviewer_id):
    c=_case(packet,case_id)
    require(reviewer_id in [r['reviewer_id'] for r in c['annotations']])
    return {'schema':'clinloop.t21.blind.v1','synthetic_only':True,'case_id':c['id'],
        'reviewer_id':reviewer_id,'patient_group':c['patient_group'],
        'documents':deepcopy([d for d in packet['documents'] if d['id'] in c['document_ids']]),
        'form':{'instances':None,'source_anchors':None,'completeness_assessment':None,'uncertainty':None},
        'qualified_identity_authenticated':False,'clinical_use_authorized':False}

@controlled
def validate_design(packet,manifest,design):
    require(integrity.digest(integrity.freeze_reference(packet))==integrity.digest(manifest))
    keys(design,{'schema_version','partition','partition_axes','case_metadata','windows','arm_labels'})
    require(type(design['schema_version']) is int and design['schema_version']==1)
    require(type(design['partition']) is str and design['partition'] in {'development','evaluation'})
    axes=design['partition_axes']
    require(type(axes) is list and all(type(x) is str for x in axes) and len(axes)==len(set(axes))
            and {'patient','document','site','temporal'}<=set(axes)<= {'patient','document','site','temporal','template'})
    require(set(axes)-{'temporal'}<=set(packet['partition_axes']))
    keys(design['windows'],{'development','evaluation'});windows={}
    for partition,w in design['windows'].items():
        keys(w,{'start','end'});a,b=instant(w['start']),instant(w['end']);require(a<=b);windows[partition]=(a,b)
    require(windows['development'][1]<windows['evaluation'][0])
    metadata=design['case_metadata'];keys(metadata,{c['id'] for c in packet['cases']})
    for c in packet['cases']:
        m=metadata[c['id']];keys(m,{'start','end','site','patient_group'})
        sites={d['site'] for d in packet['documents'] if d['id'] in c['document_ids']}
        require(type(m['site']) is str and sites=={m['site']} and m['patient_group']==c['patient_group'])
        a,b=instant(m['start']),instant(m['end']);lo,hi=windows[c['partition']]
        require(lo<=a<=b<=hi)
    keys(design['arm_labels'],ARMS)
    for arm,label in design['arm_labels'].items():
        require(type(label) is str and label in {'rules','mock','actual'} and (label!='rules' or arm=='rules-only'))
    return {'design_sha256':integrity.digest(design),'reference_sha256':integrity.digest(manifest),
        'temporal_metadata_authenticated':False,'external_sealing_verified':False,'clinical_use_authorized':False}

@controlled
def study_gate(release_pin,evidence):
    require(type(release_pin) is str and re.fullmatch('[0-9a-f]{64}',release_pin) and type(evidence) is dict)
    return {'available':False,'reason':'external_authority_unverified','release_pin':release_pin,
        'real_enrollment_authorized':False,'clinical_metrics_authorized':False,
        'pending_exclusions':[f'XP{i:02d}' for i in range(1,12)],'emergency_access_enabled':False}

@controlled
def dry_run(packet,manifest,arms,commitment,design,*,reps=100,seed=42):
    validation=validate_design(packet,manifest,design)
    require(type(arms) is dict and set(arms)<=set(ARMS))
    require(integrity.digest(commitment)==integrity.digest(integrity.freeze_predictions(arms,manifest)))
    # Verify original commitment BEFORE normalizing absent arms. An absent arm
    # remains all-unrun on the same complete eligible frame, never disappears.
    normalized={arm:deepcopy(arms.get(arm,{})) for arm in ARMS}
    result=integrity.evaluate_reference(packet,manifest,normalized,
        integrity.freeze_predictions(normalized,manifest),partition=design['partition'],reps=reps,seed=seed)
    common={'real_enrollment_authorized':False,'clinical_metrics_authorized':False,'execution':deepcopy(design['arm_labels']),
        'execution_authenticated':False,'inference_executed':False,**validation}
    if 'actual' in design['arm_labels'].values():
        return {'available':False,'reason':'actual_inference_unqualified',**common}
    return {'available':True,'evaluation':result,'original_prediction_commitment_sha256':integrity.digest(commitment),**common}

@controlled
def rare_event_upper(events,trials,alpha=.05,independent=False):
    require(type(events) is int and type(trials) is int and 0<=events<=trials<=10000000)
    require(type(alpha) in {float,int} and math.isfinite(alpha) and 0<alpha<1 and type(independent) is bool)
    result={'available':False,'upper':None,'events':events,'trials':trials,'alpha':alpha,
        'independence_authenticated':False,'clinical_safety_established':False}
    if not independent or trials==0:return {**result,'reason':'Independent Bernoulli units required; no cluster-to-instance substitution'}
    upper=(1. if events==trials else -math.expm1(math.log(alpha)/trials) if events==0
           else float(beta.isf(alpha,events+1,trials-events)))
    require(math.isfinite(upper))
    return {**result,'available':True,'upper':upper,'method':'one-sided exact binomial; independence supplied, not verified'}

@controlled
def silent_projection(surface,*,urgent=False,referral=None):
    require(type(surface) is str and surface in {'routes','jobs','cards','actions','outreach','export','graph','cache','worker','review'})
    require(type(urgent) is bool)
    result={'allowed':False,'patient_disclosure':False,'send_authorized':False,'clinical_use_authorized':False}
    if surface!='review':return result
    if urgent:
        fields={'recipient','contacted_at','channel','existing_care_route','human_reviewer','synthetic_only'}
        keys(referral,fields);require(referral['synthetic_only'] is True)
        require(all(type(referral[k]) is str and 0<len(referral[k].strip())<=512 for k in fields-{'synthetic_only'}))
        instant(referral['contacted_at'])
    return {**result,'allowed':True,'scope':'synthetic review documentation only; no patient channel or sending'}

@controlled
def annotation_record(packet,case_id,reviewer_id,labels,anchors):
    c=_case(packet,case_id);blind=blinded_packet(packet,case_id,reviewer_id)
    keys(labels,{'id','patient_group','language','instances'})
    require(type(labels) is dict and labels.get('id')==case_id and labels.get('patient_group')==c['patient_group']
            and labels.get('language')==c['reference']['language'])
    scorer._validate([labels],{},[case_id])
    if not labels['instances']:require(all(d['completeness']=='complete' for d in blind['documents']))
    keys(anchors,{i['id'] for i in labels['instances']})
    documents={d['id']:d for d in blind['documents']}
    for item in labels['instances']:
        spans=integrity._anchors(anchors[item['id']],c,documents)
        require(all((documents[a['document_id']]['source'],documents[a['document_id']]['patient'])==(item['source'],item['patient']) for a in spans))
    payload={'schema':'clinloop.t21.annotation.v1','case_id':case_id,'reviewer_id':reviewer_id,
        'labels':deepcopy(labels),'source_anchors':deepcopy(anchors),'blind_sha256':integrity.digest(blind),
        'packet_sha256':integrity.digest(packet),'origin':'synthetic_engineering','identity_authenticated':False}
    return {**payload,'sha256':integrity.digest(payload)}

@controlled
def adjudication_form(packet,case_id,adjudicator_id,records):
    c=_case(packet,case_id)
    require(adjudicator_id==c['adjudication']['reviewer_id'] and adjudicator_id not in [r['reviewer_id'] for r in c['annotations']])
    require(type(records) is list and len(records)==2 and all(type(r) is dict for r in records))
    require({r.get('reviewer_id') for r in records}=={r['reviewer_id'] for r in c['annotations']})
    candidates=[]
    for r in sorted(records,key=lambda r:r['reviewer_id']):
        try:expected=annotation_record(packet,case_id,r['reviewer_id'],r['labels'],r['source_anchors'])
        except (KeyError,TypeError):raise ValueError(ERROR) from None
        require(integrity.digest(r)==integrity.digest(expected))
        candidates.append({'submission_sha256':r['sha256'],'labels':deepcopy(r['labels']),'source_anchors':deepcopy(r['source_anchors'])})
    return {'schema':'clinloop.t21.adjudication.v1','case_id':case_id,
        'documents':deepcopy([d for d in packet['documents'] if d['id'] in c['document_ids']]),
        'candidates':candidates,'decision':None,'resolved':False,'clinical_use_authorized':False,
        'independent_human_qualification':'pending','prediction_blinded':True}


def create_silent_study_app():
    """Disposable no-data ASGI rehearsal, never a configured hospital server.

    No patient routes/stores/workers/model transports are mounted. Review packets
    remain offline. This factory cannot authorize deployment of legacy servers.
    """
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    @app.middleware('http')
    async def boundary(request,call_next):
        if request.method!='GET' or request.url.path!='/study/status' or request.url.query:
            return JSONResponse({'detail':'Study channel unavailable'},status_code=403,
                headers={'Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'",'X-Content-Type-Options':'nosniff'})
        response=await call_next(request);response.headers['Cache-Control']='no-store';return response
    @app.get('/study/status')
    def status():
        return {'synthetic_only':True,'real_enrollment_authorized':False,'clinical_metrics_authorized':False,
            'patient_channels_enabled':False,'emergency_access_enabled':False,'stores_mounted':False,
            'workers_started':False,'models_enabled':False,'review_delivery':'offline preparation only'}
    return app
