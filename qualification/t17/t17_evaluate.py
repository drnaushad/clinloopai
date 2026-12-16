"""Actual deterministic comparison, T12/T13 synthetic development integrity only."""
from pathlib import Path
import json,hashlib,sys,subprocess,time,resource
C=Path(__file__).resolve().parent.parent;E=Path(__file__).resolve().parent;R=C/'clinloopai-phase1b-t17-20261203';B=C/'clinloopai-phase1b-t16-20261203';F=C/'phase1b-t16-20261203-evidence'
sys.path[:0]=[str(R),str(R/'tests')]
from test_t16_independent_long_document import make,PACKET
from src.clinloop_engine.long_document import process_document,plan_document
from src.validation.reference_integrity import freeze_reference,freeze_predictions,evaluate_reference,digest
supplement=json.loads((F/'root-wrapped-development-reference.json').read_text())
PACKET={**PACKET,'cases':[*PACKET['cases'],*supplement['cases']]}

def write(name,value):
 p=E/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
# Baseline interpreter gets the exact same untouched reference texts. No cropping.
code="""import json,sys
sys.path.insert(0,'tests')
from test_t16_independent_long_document import make
from src.clinloop_engine.long_document import process_document
print(json.dumps({c['id']:process_document(*make(c['text'])).extraction.to_dict() for c in json.load(sys.stdin)['cases']},ensure_ascii=False))
"""
run=subprocess.run([sys.executable,'-B','-c',code],cwd=B,input=json.dumps(PACKET),capture_output=True,text=True,check=True)
baseline=json.loads(run.stdout);outputs={};receipts={};times=[]
for case in PACKET['cases']:
 env,rev=make(case['text']);start=time.perf_counter();result=process_document(env,rev)
 times.append((time.perf_counter()-start)*1000);outputs[case['id']]=result.extraction.to_dict();receipts[case['id']]=result.to_dict()
write('actual-baseline.json',baseline);write('actual-candidate.json',outputs);write('document-processing-receipts.json',receipts)
anchor_packet=json.loads((F/'t16-independent-exact-action-anchors.json').read_text())
anchor_packet['cases'].extend(supplement['anchors'])
anchors={r['case_id']:[{k:r['expected_action'][k] for k in ['start','end','quote']}] for r in anchor_packet['cases']}
established={r['case_id']:r['strict_target_assignment_established'] for r in anchor_packet['cases']}
summary={}
for projection in ['action_assertion_facts','strict_documentary_obligations']:
 packet={'schema_version':1,'synthetic_only':True,'dataset_id':'t16-'+projection,'version':'1','purpose':'development','partition_axes':['patient','document'],'governance':{'human_qualification':'pending','study_authorization':'pending','clinical_use_authorized':False},'documents':[],'cases':[]}
 arms={name:{} for name in ['baseline_full_rules','candidate_full_rules','baseline_6000_byte_ingress']}
 for case in PACKET['cases']:
  cid=case['id'];text=case['text'];doc='doc-'+cid;source=baseline[cid]['source_namespace'];patient='p';lang=case['language']
  packet['documents'].append({'id':doc,'site':'synthetic-development','source':source,'patient':patient,'document_group':doc,'version':'1','text':text,'sha256':hashlib.sha256(text.encode()).hexdigest(),'language':lang,'completeness':'complete'})
  def item(id,action,assertion,target):return {'id':id,'rule':'T16.synthetic.'+projection,'source':source,'patient':patient,'finding':target,'action':action,'episode':'synthetic-document-context:'+doc,'milestone':'assertion:'+assertion,'grounded':True,'coverage':'unresolved','closed':False,'deadline':None,'workflow':None}
  refs=[];evidence={}
  for i,expected in enumerate(case['expected_actions']):
   if projection=='strict_documentary_obligations' and expected['assertion']!='recommended':continue
   anchor=anchors[cid][i];assert text[anchor['start']:anchor['end']]==anchor['quote']
   labels=expected['finding_labels'];target=('authored-target:'+doc+':'+','.join(labels) if labels and established[cid] else None) if projection=='strict_documentary_obligations' else 'document-action:'+doc+':'+str(anchor['start'])
   ref=item('ref-'+cid+'-'+str(i),expected['action'],expected['assertion'],target);refs.append(ref);evidence[ref['id']]=[{'document_id':doc,**anchor}]
  ref={'id':cid,'patient_group':'synthetic-patient-p','language':lang,'instances':refs};rh=digest(ref)
  packet['cases'].append({'id':cid,'partition':'development','patient_group':'synthetic-patient-p','template_family':'t16-long-development','document_ids':[doc],'reference':ref,'evidence':evidence,'annotations':[{'reviewer_id':'independent-synthetic-reference-author','origin':'synthetic_engineering','reference_sha256':rh,'independent':True},{'reviewer_id':'synthetic-source-binding-check','origin':'synthetic_engineering','reference_sha256':rh,'independent':True}],'adjudication':{'state':'resolved_synthetic','reviewer_id':'synthetic-contract-record','reference_sha256':rh,'rationale':'Frozen engineering labels; not authenticated human clinical review or source identity.'}})
  for arm in arms:
   if arm=='baseline_6000_byte_ingress' and len(text.encode('utf8'))>6000:
    arms[arm][cid]={'status':'refused','instances':[],'evidence':{}};continue
   out=outputs[cid] if arm=='candidate_full_rules' else baseline[cid];instances=[];evmap={}
   for i,a in enumerate(out['actions']):
    if projection=='strict_documentary_obligations' and a['assertion']!='recommended':continue
    anchor=a['evidence'];assert text[anchor['start']:anchor['end']]==anchor['quote']
    labels=[f['label'] for f in out['findings'] if f['id'] in a['finding_ids']]
    target=('authored-target:'+doc+':'+','.join(labels) if labels and established[cid] else None) if projection=='strict_documentary_obligations' else 'document-action:'+doc+':'+str(anchor['start'])
    pred=item('pred-'+cid+'-'+str(i),a['action'],a['assertion'],target);instances.append(pred);evmap[pred['id']]=[{'document_id':doc,'start':anchor['start'],'end':anchor['end'],'quote':anchor['quote']}]
   arms[arm][cid]={'status':'accepted','instances':instances,'evidence':evmap}
 manifest=freeze_reference(packet);commitment=freeze_predictions(arms,manifest);result=evaluate_reference(packet,manifest,arms,commitment,reps=100,seed=1601)
 for name,value in [('packet',packet),('manifest',manifest),('predictions',arms),('commitment',commitment),('evaluation',result)]:write(projection+'/'+name+'.json',value)
 summary[projection]={arm:{'metrics':v['metrics'],'denominators':v['denominators'],'counts':v['counts'],'processing_coverage':v['processing_coverage'],'by_language':v['by_language'],'macro':v['macro'],'intervals':v['intervals']} for arm,v in result['metrics']['arms'].items()}
write('scientific-summary.json',{'synthetic_only':True,'actual_deterministic_extraction':True,'actual_llm_inference':False,'development_only':True,'sealed_test_used':False,'reference_case_count':len(PACKET['cases']),'independent_reference_cases':6,'root_wrapped_development_cases':4,'source_patient_clusters':1,'projections':summary,'latency_ms':times,'peak_process_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'limitations':['No clinical accuracy or superiority claim. Full-text baseline extraction and candidate use identical source/reference cohort; output facts may be unchanged.','The6000-byte ingress arm records existing refusal; it is not a truncated-text or fabricated model baseline.','Strict documentary obligations retain repeated-label unresolved identity without unsupported TP credit. Synthetic document context is not verified clinical episode/lesion truth.','All closed flags false; zero care-closure evaluation denominator.','One patient cluster: no patient-clustered confidence interval.','Mock runner timeout/cache/output tests are separate from these actual deterministic runs; no enabled LLM or actual token counts.','T13 synthetic annotation statements bind bytes, not clinician approval or authentic reference independence.']})
print(json.dumps({p:{a:v['metrics'] for a,v in arms.items()} for p,arms in summary.items()}))
