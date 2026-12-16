"""Fresh source-first synthetic expectations, not model or clinical annotations.
Evaluation prose is isolated here; implementation authors must not read this file.
"""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT));Q=Path(__file__).resolve().parent
from src.clinloop_engine.clinical_identity import PatientIdentity,SourceReference,DocumentIdentity,DocumentRevision
from src.clinloop_engine.source_identity import SourceIdentity
from src.validation.reference_integrity import freeze_reference,digest

CASES=[]
CORE='core_needle_biopsy';FNA='fine_needle_aspiration';GENERIC='biopsy_unspecified'
def add(cid,lang,parts,specs,split='evaluation',feature='explicit-context'):
    text=''.join(parts);offsets=[sum(map(len,parts[:i])) for i in range(len(parts))]
    instances=[]
    for n,(label,action,episode,deadline,anchors) in enumerate(specs,1):
        evidence=[dict(start=offsets[i],end=offsets[i]+len(parts[i]),quote=parts[i]) for i in anchors]
        assert all(text[e['start']:e['end']]==e['quote'] for e in evidence)
        instances.append(dict(id=f'{cid}-ref-{n}',label=label,action=action,episode=episode,deadline=deadline,evidence=evidence))
    CASES.append(dict(id=cid,split=split,language=lang,patient='adaptive-patient-'+cid,source=['adaptive-synthetic','documentary'],template_family='adaptive-template-'+cid,
        documents=[dict(local_id='adaptive-report-'+cid,version='1',text=text,text_status='complete')],reference_instances=instances,feature=feature))
# Public development statements establish the exact supported grammar before code.
add('AD01','en',['Left breast mass Q measures 17 mm.\n','Core needle biopsy of mass Q is recommended.\n','For core needle biopsy of mass Q: episode Encounter/adq; deadline 2027-04-01T09:00:00+09:00.\n'],[('Q',CORE,'Encounter/adq','2027-04-01T09:00:00+09:00',[0,1,2])],'development')
add('AD02','en',['Right breast lesion R measures 4 mm.\n','Fine needle aspiration of lesion R is recommended.\n','For fine needle aspiration of lesion R: episode Encounter/adr; deadline 2027-04-02T11:00:00+09:00.\n'],[('R',FNA,'Encounter/adr','2027-04-02T11:00:00+09:00',[0,1,2])],'development')
add('AD03','en',['Left breast mass S measures 19 mm.\n','Biopsy of mass S is recommended.\n','For biopsy of mass S: episode Encounter/ads1; deadline 2027-04-03T10:00:00+09:00.\n','For biopsy of mass S: episode Encounter/ads2; deadline 2027-04-04T10:00:00+09:00.\n'],[('S',GENERIC,None,None,[0,1,2,3])],'development','conflicting-context')
add('AD04','en',['Right breast mass T measures 9 mm.\n','Core needle biopsy of mass T is recommended.\n','Episode: Encounter/adt. Deadline: 2027-04-05T12:00:00+09:00.\n'],[('T',CORE,None,None,[0,1,2])],'development','unscoped-metadata')
add('AD05','ko',['좌측 유방 종괴 R은 13 mm입니다.\n','종괴 R에 대한 중심부 바늘 생검을 권고합니다.\n','종괴 R의 중심부 바늘 생검 메타데이터: 에피소드 Encounter/adkr; 기한 2027-04-06T09:30:00+09:00.\n'],[('R',CORE,'Encounter/adkr','2027-04-06T09:30:00+09:00',[0,1,2])],'development')
add('AD06','ko',['우측 유방 병변 S는 8 mm입니다.\n','병변 S에 대한 세침 흡인을 권고합니다.\n','병변 S의 세침 흡인 메타데이터는 확정되지 않았습니다: 에피소드 Encounter/adks; 기한 2027-04-07T13:00:00+09:00.\n'],[('S',FNA,None,None,[0,1,2])],'development','negated-metadata')
add('AD07','ko',['최종 유방 검사. 의심스러운 유방 종괴가 없습니다.\n','생검을 권고하지 않습니다. 과거 세침 흡인 시행 기록은 현재 권고가 아닙니다.\n'],[],'development','complete-negative')
add('AD08','ko',['좌측 유방 종괴 N은 10 mm입니다.\n','우측 유방 병변 P는 6 mm입니다.\n','종괴 N에 대한 중심부 바늘 생검을 권고합니다.\n','병변 P에 대한 세침 흡인을 권고합니다.\n','종괴 N의 중심부 바늘 생검 메타데이터: 에피소드 Encounter/adkn; 기한 2027-04-08T10:00:00+09:00.\n','병변 P의 세침 흡인 메타데이터: 에피소드 Encounter/adkp; 기한 2027-04-09T14:00:00+09:00.\n'],[('N',CORE,'Encounter/adkn','2027-04-08T10:00:00+09:00',[0,2,4]),('P',FNA,'Encounter/adkp','2027-04-09T14:00:00+09:00',[1,3,5])],'development','multiple-target-method-context')
# Separate prospective synthetic evaluation; no previous evaluation texts used.
add('AE01','en',['Final breast scan. Left breast lesion U is 18 mm at 8 o\'clock.\n','Core needle biopsy of lesion U is recommended.\n','For core needle biopsy of lesion U: episode EpisodeOfCare/aeu; deadline 2027-05-11T08:00:00+09:00.\n'],[('U',CORE,'EpisodeOfCare/aeu','2027-05-11T08:00:00+09:00',[0,1,2])])
add('AE02','en',['Right breast mass V is 12 mm.\n','Left breast lesion W is 5 mm.\n','Biopsy of mass V is recommended.\n','Fine needle aspiration of lesion W is recommended.\n','For fine needle aspiration of lesion W: episode Encounter/aew; deadline 2027-05-13T15:00:00+09:00.\n','For biopsy of mass V: episode Encounter/aev; deadline 2027-05-12T10:00:00+09:00.\n'],[('V',GENERIC,'Encounter/aev','2027-05-12T10:00:00+09:00',[0,2,5]),('W',FNA,'Encounter/aew','2027-05-13T15:00:00+09:00',[1,3,4])],feature='reordered-multiple-context')
add('AE03','en',['Final bilateral breast review. No suspicious mass is identified.\n','Core needle biopsy is not recommended. Sampling in 2022 is historical only.\n','If symptoms change, a specialist review may be requested.\n'],[],feature='negative-history-conditional')
add('AE04','en',['Right breast mass X measures 20 mm.\n','Core needle biopsy of mass X is recommended.\n','For core needle biopsy of mass X: episode Encounter/aex1; deadline 2027-05-14T09:00:00+09:00.\n','For core needle biopsy of mass X: episode Encounter/aex2; deadline 2027-05-14T09:00:00+09:00.\n'],[('X',CORE,None,None,[0,1,2,3])],feature='conflicting-context-eligible')
add('AE05','en',['Left breast lesion Y measures 7 mm.\n','Fine needle aspiration of lesion Y is recommended.\n','For core needle biopsy of lesion Y: episode Encounter/aey; deadline 2027-05-15T13:30:00+09:00.\n'],[('Y',FNA,None,None,[0,1,2])],feature='wrong-method-context-eligible')
en_fill=''.join(f'Acquisition log {i:03d}: source images retained in sequence; no sampling recommendation is stated in this log entry.\n' for i in range(70))
add('AE06','en',['Final breast ultrasound — left breast mass Z is 16 × 11 × 9 mm; marker δ.\n',en_fill,'Core needle\nbiopsy of mass Z is recommended.\n','For core needle biopsy of mass Z: episode Encounter/aez; deadline 2027-05-16T16:00:00+09:00.\n'],[('Z',CORE,'Encounter/aez','2027-05-16T16:00:00+09:00',[0,2,3])],feature='long-unicode-distant-softwrap')
add('AE07','ko',['최종 유방 초음파. 좌측 유방 종괴 가는 21 mm입니다.\n','종괴 가에 대한 중심부 바늘 생검을 권고합니다.\n','종괴 가의 중심부 바늘 생검 메타데이터: 에피소드 EpisodeOfCare/aeka; 기한 2027-05-17T09:00:00+09:00.\n'],[('가',CORE,'EpisodeOfCare/aeka','2027-05-17T09:00:00+09:00',[0,1,2])])
add('AE08','ko',['우측 유방 병변 나는 11 mm입니다.\n','좌측 유방 종괴 다는 6 mm입니다.\n','병변 나에 대한 생검을 권고합니다.\n','종괴 다에 대한 세침 흡인을 권고합니다.\n','종괴 다의 세침 흡인 메타데이터: 에피소드 Encounter/aekd; 기한 2027-05-19T14:30:00+09:00.\n','병변 나의 생검 메타데이터: 에피소드 Encounter/aekn; 기한 2027-05-18T08:30:00+09:00.\n'],[('나',GENERIC,'Encounter/aekn','2027-05-18T08:30:00+09:00',[0,2,5]),('다',FNA,'Encounter/aekd','2027-05-19T14:30:00+09:00',[1,3,4])],feature='multiple-reordered-context')
add('AE09','ko',['유방 검사 최종 판독. 새로 생긴 의심 종괴는 없습니다.\n','중심부 바늘 생검을 권고하지 않습니다. 과거 시행한 생검은 현재 권고가 아닙니다.\n'],[],feature='complete-negative')
add('AE10','ko',['좌측 유방 병변 라는 8 mm입니다.\n','병변 라에 대한 중심부 바늘 생검을 권고합니다.\n','병변 라의 중심부 바늘 생검 메타데이터는 부정확하여 사용하지 않습니다: 에피소드 Encounter/aekr; 기한 2027-05-20T11:00:00+09:00.\n'],[('라',CORE,None,None,[0,1,2])],feature='negated-context-eligible')
add('AE11','ko',['최종 검사. 양측 유방에 여러 종괴가 있으며 개별 표지는 없습니다.\n','이 종괴들에 대한 생검을 권고합니다.\n','에피소드 Encounter/aekm; 기한 2027-05-21T12:00:00+09:00.\n'],[(None,GENERIC,None,None,[0,1,2])],feature='unresolved-plural-and-context-eligible')
ko_fill=''.join(f'검사 관리 기록 {i:03d}: 원본 영상을 촬영 순서대로 보관하였으며 이 줄은 영상 관리만 기록합니다.\n' for i in range(65))
add('AE12','ko',['최종 유방 초음파 — 우측 유방 병변 마는 14 × 10 × 8 mm입니다. 표식은 λ입니다.\n',ko_fill,'병변 마에 대한 중심부 바늘\n생검을 권고합니다.\n','병변 마의 중심부 바늘 생검 메타데이터: 에피소드 Encounter/aekma; 기한 2027-05-22T10:15:00+09:00.\n'],[('마',CORE,'Encounter/aekma','2027-05-22T10:15:00+09:00',[0,2,3])],feature='long-unicode-distant-softwrap')

def save(name,v): (Q/name).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def freeze():
    docs=[];rows=[]
    for c in CASES:
        source=SourceIdentity(*c['source'],());p=PatientIdentity(source,c['patient']);d=c['documents'][0]
        rev=DocumentRevision(DocumentIdentity(SourceReference(p,'DiagnosticReport/'+d['local_id'])),d['version'],d['text'],d['text_status'])
        items=[];evidence={}
        for a in c['reference_instances']:
            items.append(dict(id=a['id'],rule='continuous-documentary-instance',source=p.namespace,patient=p.local_id,finding=rev.id+':authored-label:'+a['label'] if a['label'] is not None else None,action=a['action'],episode=a['episode'],milestone='sampling_performed',grounded=True,coverage='unresolved',closed=False,deadline=a['deadline'],workflow=None))
            evidence[a['id']]=[dict(document_id=c['id'],**e) for e in a['evidence']]
        ref=dict(id=c['id'],patient_group=c['patient'],language=c['language'],instances=items);h=digest(ref)
        docs.append(dict(id=c['id'],site='adaptive-site-'+c['id'],source=p.namespace,patient=p.local_id,document_group=d['local_id'],version=d['version'],text=d['text'],sha256=hashlib.sha256(d['text'].encode()).hexdigest(),language=c['language'],completeness='complete'))
        rows.append(dict(id=c['id'],partition=c['split'],patient_group=c['patient'],template_family=c['template_family'],document_ids=[c['id']],reference=ref,evidence=evidence,annotations=[dict(reviewer_id='simulated-engineering-slot-'+str(n),origin='synthetic_engineering',reference_sha256=h,independent=True) for n in [1,2]],adjudication=dict(state='resolved_synthetic',reviewer_id='simulated-engineering-resolution',reference_sha256=h,rationale='One independent engineering author; reviewer slots and resolution are simulated, not human or clinician labels. Complete source-authored documentary expectations only; unresolved identity retained eligible.')))
    packet=dict(schema_version=1,synthetic_only=True,dataset_id='adaptive-independent-20261214',version='1',purpose='sealed_simulation',partition_axes=['patient','document','site','template'],governance=dict(human_qualification='pending',study_authorization='pending',clinical_use_authorized=False),documents=docs,cases=rows)
    manifest=freeze_reference(packet)
    save('development.json',dict(schema_version=1,synthetic_only=True,cases=[c for c in CASES if c['split']=='development']))
    save('evaluation-input-sealed.json',dict(schema_version=1,synthetic_only=True,cases=[c for c in CASES if c['split']=='evaluation']))
    save('frozen-reference-sealed.json',packet);save('frozen-manifest.json',manifest)
    counts={p:dict(cases=sum(c['split']==p for c in CASES),instances=sum(len(c['reference_instances']) for c in CASES if c['split']==p),unknown_identity_instances=sum(a['label'] is None or a['episode'] is None for c in CASES if c['split']==p for a in c['reference_instances']),language_cases={l:sum(c['split']==p and c['language']==l for c in CASES) for l in ['en','ko']}) for p in ['development','evaluation']}
    summary=dict(schema_version=1,counts=counts,packet_digest=manifest['packet_sha256'],manifest_digest=digest(manifest),baseline='08902934cc17bb50ca58c9a0055d2405c35e2a5d',clinical_use_authorized=False,annotation_origin='one independent synthetic engineering author; protocol reviewer slots explicitly simulated; not clinicians',evidence='Author-selected original segments; offsets mechanically derived from concatenation, exact original Unicode slice checked',prior_evaluation_texts_read=False,predictions_read=False,inference_executed=False)
    save('freeze-summary.json',summary);print(json.dumps(summary))
if __name__=='__main__':freeze()
