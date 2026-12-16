"""Source-first synthetic documentary annotation, never an extraction implementation.

Authored before evaluation execution; no model outputs or historical packet text read.
Numeric offsets are calculated solely by concatenating authored prefix/quote segments,
then exact-slice checked. This arithmetic is not semantic annotation or inference.
"""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.clinloop_engine.clinical_identity import PatientIdentity, SourceReference, DocumentIdentity, DocumentRevision
from src.clinloop_engine.source_identity import SourceIdentity
from src.validation.reference_integrity import digest, freeze_reference

OUT = Path(__file__).resolve().parent

def save(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n')

CASES = []
def case(cid, lang, parts, specs, *, split='evaluation', feature='single'):
    text = ''.join(parts)
    offsets = [sum(len(p) for p in parts[:i]) for i in range(len(parts))]
    authored = []
    for n, (label, action, episode, deadline, indices) in enumerate(specs, 1):
        anchors = [dict(start=offsets[i], end=offsets[i] + len(parts[i]), quote=parts[i]) for i in indices]
        assert all(text[a['start']:a['end']] == a['quote'] for a in anchors)
        authored.append(dict(id=f'{cid}-ref-{n}', label=label, action=action, episode=episode,
                             deadline=deadline, evidence=anchors))
    CASES.append(dict(id=cid, split=split, language=lang, patient='integration-patient-' + cid,
        source=['integration-synthetic-institution', 'integration-documentary-source'],
        template_family='integration-template-' + cid, feature=feature,
        documents=[dict(local_id='integration-report-' + cid, version='1', text=text, text_status='complete')],
        reference_instances=authored))

core='core_needle_biopsy'
fna='fine_needle_aspiration'
biopsy='biopsy_unspecified'
case('I01','en',[
    'Breast ultrasound, final. Left breast mass A measures 13 mm at 2 o\'clock.\n',
    'Core needle biopsy of mass A is recommended. Episode: Encounter/ie01. Due: 2027-01-14T09:00:00+09:00.\n'
], [('A',core,'Encounter/ie01','2027-01-14T09:00:00+09:00',[0,1])])
case('I02','en',[
    'Final breast ultrasound. Right breast lesion B is 7 mm; left breast lesion C is 10 mm.\n',
    'Fine needle aspiration of lesion B is recommended. Episode: Encounter/ie02b. Due: 2027-01-16T11:00:00+09:00.\n',
    'Core needle biopsy of lesion C is recommended. Episode: Encounter/ie02c. Due: 2027-01-20T15:30:00+09:00.\n'
], [('B',fna,'Encounter/ie02b','2027-01-16T11:00:00+09:00',[0,1]),('C',core,'Encounter/ie02c','2027-01-20T15:30:00+09:00',[0,2])],feature='multiple-target-and-method')
case('I03','en',[
    'Final breast assessment. No suspicious breast mass is present.\n',
    'Biopsy is not recommended. Previous core needle biopsy was performed in 2024.\n',
    'If a new palpable abnormality develops, specialist review may be considered.\n'
], [],feature='complete-negative-historical-conditional')
case('I04','en',[
    'Final breast ultrasound. Left breast masses D and E measure 8 mm and 9 mm.\n',
    'Core needle biopsy of one of these masses is recommended; the target is not specified. Episode: Encounter/ie04. Due: 2027-02-01T10:00:00+09:00.\n'
], [(None,core,'Encounter/ie04','2027-02-01T10:00:00+09:00',[0,1])],feature='eligible-unresolved-target')
case('I05','en',[
    'Amended breast report. Right breast mass F measures 12 mm.\n',
    'Biopsy of mass F is recommended. Episode is recorded as both Encounter/ie05a and Encounter/ie05b; neither is confirmed. Due: 2027-02-03T12:00:00+09:00.\n'
], [('F',biopsy,None,'2027-02-03T12:00:00+09:00',[0,1])],feature='eligible-conflicting-episode')
en_padding = ''.join(f'Technical note {n:03d}: Images were archived in acquisition order; this note records image handling only.\n' for n in range(75))
case('I06','en',[
    'Final report — breast ultrasound. Left breast mass G measures 11 × 8 × 7 mm; marker: α.\n',
    en_padding,
    'Recommendation for mass G: core needle\nbiopsy is recommended. Episode: Encounter/ie06. Due: 2027-02-05T08:15:00+09:00.\n'
], [('G',core,'Encounter/ie06','2027-02-05T08:15:00+09:00',[0,2])],feature='long-distant-unicode-soft-wrap')
case('I07','ko',[
    '유방 초음파 최종 판독. 좌측 유방 종괴 H는 14 mm이며 3시 방향에 있습니다.\n',
    '종괴 H에 대한 중심부 바늘 생검을 권고합니다. 진료 에피소드: Encounter/ik07. 기한: 2027-01-15T09:20:00+09:00.\n'
], [('H',core,'Encounter/ik07','2027-01-15T09:20:00+09:00',[0,1])])
case('I08','ko',[
    '최종 유방 초음파. 우측 유방 병변 J는 6 mm, 좌측 유방 병변 K는 15 mm입니다.\n',
    '병변 J에 대한 세침 흡인을 권고합니다. 진료 에피소드: Encounter/ik08j. 기한: 2027-01-18T13:00:00+09:00.\n',
    '병변 K에 대한 중심부 바늘 생검을 권고합니다. 진료 에피소드: Encounter/ik08k. 기한: 2027-01-22T16:00:00+09:00.\n'
], [('J',fna,'Encounter/ik08j','2027-01-18T13:00:00+09:00',[0,1]),('K',core,'Encounter/ik08k','2027-01-22T16:00:00+09:00',[0,2])],feature='multiple-target-and-method')
case('I09','ko',[
    '최종 유방 판독. 의심스러운 유방 종괴가 없습니다.\n',
    '생검을 권고하지 않습니다. 2023년에 세침 흡인을 시행했습니다.\n',
    '새로운 증상이 생기면 전문의 상담을 고려할 수 있습니다.\n'
], [],feature='complete-negative-historical-conditional')
case('I10','ko',[
    '최종 유방 초음파. 좌측 유방에 여러 종괴가 관찰됩니다. 개수와 개별 표지는 명시되지 않았습니다.\n',
    '이 종괴들에 대한 생검을 권고합니다. 진료 에피소드: Encounter/ik10. 기한: 2027-02-02T10:30:00+09:00.\n'
], [(None,biopsy,'Encounter/ik10','2027-02-02T10:30:00+09:00',[0,1])],feature='eligible-unresolved-plural-group')
case('I11','ko',[
    '정정 유방 보고서. 유방 종괴 L은 9 mm입니다. 좌측과 우측이 모두 기재되어 위치가 상충합니다.\n',
    '종괴 L에 대한 중심부 바늘 생검을 권고합니다. 진료 에피소드: Encounter/ik11. 기한: 2027-02-04T14:00:00+09:00.\n'
], [(None,core,'Encounter/ik11','2027-02-04T14:00:00+09:00',[0,1])],feature='eligible-conflicting-target-scope')
ko_padding = ''.join(f'영상 관리 기록 {n:03d}: 원본 영상은 촬영 순서대로 보관하였으며 이 문장은 영상 관리 정보만 기록합니다.\n' for n in range(65))
case('I12','ko',[
    '유방 초음파 최종 보고 — 좌측 유방 종괴 M은 12 × 9 × 6 mm입니다. 표식은 Ω입니다.\n',
    ko_padding,
    '종괴 M에 대한 중심부 바늘\n생검을 권고합니다. 진료 에피소드: Encounter/ik12. 기한: 2027-02-06T09:45:00+09:00.\n'
], [('M',core,'Encounter/ik12','2027-02-06T09:45:00+09:00',[0,2])],feature='long-distant-unicode-soft-wrap')
# Separate development cases use separate patients, documents, sites and template families.
case('D01','en',[
    'Breast diagnostic summary. Right breast mass N is 16 mm.\n',
    'Biopsy of mass N is recommended. Episode: Encounter/id01. Due: 2027-03-01T10:00:00+09:00.\n'
], [('N',biopsy,'Encounter/id01','2027-03-01T10:00:00+09:00',[0,1])],split='development')
case('D02','en',[
    'Breast review, complete. A stable benign cyst is described.\n',
    'Core needle biopsy is not recommended; aspiration was cancelled.\n'
], [],split='development',feature='negative')
case('D03','ko',[
    '유방 검사 요약. 우측 유방 병변 P는 5 mm입니다.\n',
    '병변 P에 대한 세침 흡인을 권고합니다. 진료 에피소드: Encounter/id03. 기한: 2027-03-03T11:00:00+09:00.\n'
], [('P',fna,'Encounter/id03','2027-03-03T11:00:00+09:00',[0,1])],split='development')
case('D04','ko',[
    '유방 검사 기록. 양측 유방에 여러 종괴가 있으며 개별 표지는 없습니다.\n',
    '이 종괴들에 대한 중심부 바늘 생검을 권고합니다. 에피소드는 기록되지 않았습니다. 기한: 2027-03-05T15:00:00+09:00.\n'
], [(None,core,None,'2027-03-05T15:00:00+09:00',[0,1])],split='development',feature='eligible-unresolved-target-and-episode')

def freeze():
    docs, rows = [], []
    for c in CASES:
        d=c['documents'][0]
        source=SourceIdentity(*c['source'], ())
        patient=PatientIdentity(source,c['patient'])
        rev=DocumentRevision(DocumentIdentity(SourceReference(patient,'DiagnosticReport/'+d['local_id'])),d['version'],d['text'],d['text_status'])
        items=[]; evidence={}
        for a in c['reference_instances']:
            item=dict(id=a['id'],rule='continuous-documentary-instance',source=patient.namespace,patient=patient.local_id,
                finding=rev.id+':authored-label:'+a['label'] if a['label'] is not None else None,
                action=a['action'],episode=a['episode'],milestone='sampling_performed',grounded=True,
                coverage='unresolved',closed=False,deadline=a['deadline'],workflow=None)
            items.append(item)
            evidence[item['id']]=[dict(document_id=c['id'],**e) for e in a['evidence']]
        ref=dict(id=c['id'],patient_group=c['patient'],language=c['language'],instances=items)
        h=digest(ref)
        docs.append(dict(id=c['id'],site='integration-synthetic-site-'+c['id'],source=patient.namespace,patient=patient.local_id,
            document_group=d['local_id'],version=d['version'],text=d['text'],sha256=hashlib.sha256(d['text'].encode()).hexdigest(),
            language=c['language'],completeness='complete'))
        rows.append(dict(id=c['id'],partition=c['split'],patient_group=c['patient'],template_family=c['template_family'],document_ids=[c['id']],
            reference=ref,evidence=evidence,annotations=[dict(reviewer_id='simulated-engineering-slot-'+str(n),origin='synthetic_engineering',reference_sha256=h,independent=True) for n in (1,2)],
            adjudication=dict(state='resolved_synthetic',reviewer_id='simulated-engineering-resolution',reference_sha256=h,
                rationale='Source-authored synthetic documentary expectations. Reviewer slots and adjudication are simulations by one author, not independent human annotation or clinician review. Unresolved identity stays eligible and is not credited as biological identity.')))
    packet=dict(schema_version=1,synthetic_only=True,dataset_id='integration-independent-20261213-v2',version='2',purpose='sealed_simulation',
        partition_axes=['patient','document','site','template'],governance=dict(human_qualification='pending',study_authorization='pending',clinical_use_authorized=False),documents=docs,cases=rows)
    manifest=freeze_reference(packet)
    save('reference-packet-independent.json',dict(schema_version=1,synthetic_only=True,cases=CASES))
    save('frozen-reference.json',packet)
    save('frozen-manifest.json',manifest)
    save('development-cases.json',dict(schema_version=1,synthetic_only=True,cases=[c for c in CASES if c['split']=='development']))
    totals={p:{'cases':sum(c['split']==p for c in CASES),'instances':sum(len(c['reference_instances']) for c in CASES if c['split']==p),
        'language_cases':{l:sum(c['split']==p and c['language']==l for c in CASES) for l in ('en','ko')},
        'unknown_identity_instances':sum(a['label'] is None or a['episode'] is None for c in CASES if c['split']==p for a in c['reference_instances'])} for p in ('development','evaluation')}
    save('freeze-summary.json',dict(schema_version=1,baseline='cea451c4',counts=totals,packet_sha256=manifest['packet_sha256'],manifest_sha256=digest(manifest),
        annotation_origin='one independent engineering author; two reviewer slots and adjudicator are explicitly simulated',
        endpoint='T12 documentary finding-label/action/explicit-episode/sampling_performed identity; no biological identity or clinical truth',
        exact_evidence='Original Unicode codepoint half-open spans; author-selected segments with arithmetic offsets, exact-slice checked',
        unknowns_retained=True,inference_executed=False,model_outputs_inspected=False,historical_reference_texts_read=False))
    print(json.dumps(totals,sort_keys=True))
    print('packet_sha256',manifest['packet_sha256'])
    print('manifest_sha256',digest(manifest))

if __name__=='__main__':freeze()
