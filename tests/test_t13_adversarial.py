"""Independent synthetic-only adversarial T13 probes; source untouched."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from src.validation import reference_integrity as ri

FIXTURE=Path(__file__).parent/'fixtures'/'t13_reference_integrity_reference.json'
def load():
    data=json.loads(FIXTURE.read_text(encoding='utf8'))
    return data['packet'],data['arms']
def run(packet,arms):
    manifest=ri.freeze_reference(packet)
    return ri.evaluate_reference(packet,manifest,arms,ri.freeze_predictions(arms,manifest),reps=2)

class T13Adversarial(unittest.TestCase):
    def test_manifest_comparison_preserves_json_types(self):
        for target,field,value in [('reference','schema_version',True),('reference','genuine_sealing_established',0),('prediction','schema_version',True),('prediction','chronology_authenticated',0)]:
            with self.subTest(target=target,field=field):
                packet,arms=load();manifest=ri.freeze_reference(packet)
                if target=='reference':manifest[field]=value
                commitment=ri.freeze_predictions(arms,manifest)
                if target=='prediction':commitment[field]=value
                with self.assertRaises(ValueError):ri.evaluate_reference(packet,manifest,arms,commitment,reps=2)

    def test_malformed_prediction_items_fail_with_review_error(self):
        for item in (None,1,[],{'id':[]}):
            with self.subTest(item=item):
                packet,arms=load();arms['candidate']['case_en_positive']['instances']=[item]
                with self.assertRaisesRegex(ValueError,'Reference integrity requires review'):run(packet,arms)

    def test_surrogate_source_fails_with_generic_review_error(self):
        packet,arms=load();packet['documents'][0]['text']='private\ud800source'
        with self.assertRaisesRegex(ValueError,'Reference integrity requires review'):run(packet,arms)

    def test_reference_cannot_borrow_other_document_patient_identity(self):
        packet,arms=load();c=packet['cases'][0];c['reference']['instances'][0]['patient']='other_patient'
        sha=ri.digest(c['reference'])
        for a in c['annotations']:a['reference_sha256']=sha
        c['adjudication']['reference_sha256']=sha
        with self.assertRaises(ValueError):run(packet,arms)

    def test_case_language_matches_source_metadata(self):
        packet,arms=load();c=packet['cases'][0];c['reference']['language']='ko'
        sha=ri.digest(c['reference'])
        for a in c['annotations']:a['reference_sha256']=sha
        c['adjudication']['reference_sha256']=sha
        with self.assertRaises(ValueError):run(packet,arms)

    def test_nfkc_duplicate_in_unselected_partition_is_blocked(self):
        packet,arms=load();d=packet['documents'][-1]
        text=next(d['text'] for d in packet['documents'] if d['id']=='doc_negative_0')
        d['text']=''.join(chr(ord(ch)+0xfee0) if '!'<=ch<='~' else ch for ch in text)
        d['sha256']=hashlib.sha256(d['text'].encode()).hexdigest()
        with self.assertRaises(ValueError):run(packet,arms)

    def test_evidence_only_change_between_third_arm_is_disposed(self):
        packet,arms=load();arms['third']=copy.deepcopy(arms['baseline']);c=packet['cases'][0];d=packet['documents'][0]
        arms['third'][c['id']]['evidence'][c['reference']['instances'][0]['id']]=[{'document_id':d['id'],'start':0,'end':len(d['text']),'quote':d['text']}]
        result=run(packet,arms)
        pairs={tuple(e['details'][k] for k in ('before_arm','after_arm')) for e in result['ledger'] if e['type']=='prediction_change' and e['case_id']==c['id']}
        self.assertEqual(pairs,{('baseline','candidate'),('baseline','third'),('candidate','third')})

    def test_negative_false_positive_context_is_not_prediction_support(self):
        packet,arms=load();pred=copy.deepcopy(arms['baseline']['case_en_positive']['instances'][0]);pred.update(id='fp_negative',grounded=False)
        arms['candidate']['case_negative']={'status':'accepted','instances':[pred]}
        result=run(packet,arms)
        events=[e for e in result['ledger'] if e['case_id']=='case_negative' and e['type']=='false_positive']
        self.assertEqual(len(events),1);self.assertEqual(events[0]['anchor_role'],'case_context_not_prediction_support')
        self.assertFalse(result['ledger_causality_adjudicated']);self.assertEqual(events[0]['disposition'],'pending_independent_review')

    def test_changed_predictions_block_before_t12(self):
        packet,arms=load();manifest=ri.freeze_reference(packet);commitment=ri.freeze_predictions(arms,manifest)
        arms['candidate']['case_negative']['status']='refused'
        with patch.object(ri.scorer,'paired_compare',side_effect=AssertionError('scorer reached')) as scorer:
            with self.assertRaises(ValueError):ri.evaluate_reference(packet,manifest,arms,commitment)
            scorer.assert_not_called()

    def test_zero_width_prediction_anchor_is_rejected(self):
        packet,arms=load();a=arms['candidate']['case_ko_positive']['evidence']['instance_ko_positive_0'][0];a.update(end=a['start'],quote='')
        with self.assertRaises(ValueError):run(packet,arms)

if __name__=='__main__':unittest.main()
