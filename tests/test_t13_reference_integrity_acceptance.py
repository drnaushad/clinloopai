"""Independent T13 contract authored/frozen before reference-integrity source.

All reviewers/patients/sites are simulated engineering declarations. Fixture
provenance must never become a claim of independent human clinical validation.
"""
import copy
import hashlib
import json
from pathlib import Path
import unittest

from src.validation.reference_integrity import (
    digest, freeze_reference, freeze_predictions, evaluate_reference,
)
from src.validation.instance_accuracy import paired_compare

FIXTURE = Path(__file__).parent / 'fixtures' / 't13_reference_integrity_reference.json'
FIXTURE_SHA256 = '609cf0a97b17ec24d967924239853b94d5555f585d673706ed12a740db576cd6'


def load():
    data = json.loads(FIXTURE.read_text(encoding='utf-8'))
    return data['packet'], data['arms']


def independent_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
        separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()


def resign(case):
    sha = independent_digest(case['reference'])
    for annotation in case['annotations']:
        annotation['reference_sha256'] = sha
    case['adjudication']['reference_sha256'] = sha


def run(packet, arms, **kwargs):
    manifest = freeze_reference(packet)
    predictions = freeze_predictions(arms, manifest)
    return evaluate_reference(packet, manifest, arms, predictions, reps=20, seed=42, **kwargs)


class T13IndependentReferenceAcceptance(unittest.TestCase):
    def test_frozen_fixture_and_canonical_digest(self):
        self.assertEqual(hashlib.sha256(FIXTURE.read_bytes()).hexdigest(), FIXTURE_SHA256)
        value = {'한글': ['é', 1, False, None], 'a': {'b': 2}}
        self.assertEqual(digest(value), independent_digest(value))
        self.assertEqual(digest(dict(reversed(list(value.items())))), digest(value))

    def test_round_trip_preserves_t12_all_eligible_metrics(self):
        packet, arms = load()
        before = copy.deepcopy((packet, arms))
        got = run(packet, arms)
        refs = [c['reference'] for c in packet['cases'] if c['partition']=='development']
        metric_arms = {arm:{cid:{k:v for k,v in pred.items() if k!='evidence'} for cid,pred in preds.items()} for arm,preds in arms.items()}
        expected = paired_compare(refs, metric_arms, eligible_case_ids=[r['id'] for r in refs],
            reference_scope='externally_verified_synthetic', reps=20, seed=42)
        self.assertEqual(got['metrics'], expected)
        self.assertEqual((packet, arms), before)
        self.assertIs(got['clinical_use_authorized'], False)
        self.assertEqual(expected['arms']['baseline']['metrics']['fn'], 1)
        self.assertEqual(expected['arms']['candidate']['metrics']['fn'], 4)
        self.assertEqual(expected['arms']['candidate']['denominators']['eligible_cases'], 7)

    def test_missing_prediction_is_unrun_and_never_drops_case(self):
        packet, arms = load()
        del arms['candidate']['case_ko_positive']
        got = run(packet, arms)['metrics']['arms']['candidate']
        self.assertEqual(got['denominators']['eligible_cases'], 7)
        self.assertEqual(got['processing_coverage']['unrun'], 1)
        self.assertEqual(got['metrics']['fn'], 5)

    def test_ledger_has_source_bound_changed_case_dispositions(self):
        packet, arms = load()
        ledger = run(packet, arms)['ledger']
        self.assertIsInstance(ledger, list)
        changed = {cid for cid in arms['baseline'] if arms['baseline'][cid]!=arms['candidate'][cid]}
        witnessed = set()
        case_map = {c['id']: c for c in packet['cases']}
        for event in ledger:
            self.assertIsInstance(event, dict)
            self.assertIsInstance(event['type'], str)
            self.assertIn(event['arm'], arms)
            self.assertIn(event['case_id'], case_map)
            allowed = [a for anchors in case_map[event['case_id']]['evidence'].values() for a in anchors]
            self.assertIsInstance(event['source_anchors'], list)
            for anchor in event['source_anchors']:
                self.assertIn(anchor, allowed)
            if event['case_id'] in changed:
                self.assertTrue(event['source_anchors'])
                witnessed.add(event['case_id'])
        self.assertEqual(witnessed, changed)

    def test_grounded_accepted_predictions_need_exact_source_witnesses(self):
        for mutation in ('missing', 'invented_quote', 'other_case_document', 'boolean_offset'):
            packet,arms=load();pred=arms['candidate']['case_ko_positive']
            anchor=pred['evidence']['instance_ko_positive_0'][0]
            if mutation=='missing':pred.pop('evidence')
            elif mutation=='invented_quote':anchor['quote']='unsupported source text'
            elif mutation=='other_case_document':anchor['document_id']='doc_en_positive_0'
            else:anchor['start']=True
            with self.subTest(reason=mutation),self.assertRaises(ValueError):run(packet,arms)

    def test_unverified_nonaccepted_claims_remain_source_bound_in_ledger(self):
        packet,arms=load();pred=arms['candidate']['case_incomplete'];pred.pop('evidence')
        result=run(packet,arms)
        self.assertEqual(result['metrics']['arms']['candidate']['metrics']['fn'],4)
        events=[e for e in result['ledger'] if e['arm']=='candidate' and e['case_id']=='case_incomplete']
        self.assertTrue(events)
        self.assertTrue(any(e.get('source_anchors') for e in events))

    def test_frozen_packet_mutations_fail_even_when_truth_is_unchanged(self):
        for field in ('version', 'dataset_id', 'purpose', 'source_text', 'review_rationale', 'partition_axes'):
            with self.subTest(field=field):
                packet, arms = load(); manifest=freeze_reference(packet)
                commitment=freeze_predictions(arms, manifest)
                if field=='source_text': packet['documents'][0]['text']+=' edited'
                elif field=='review_rationale': packet['cases'][0]['adjudication']['rationale']+=' changed'
                elif field=='partition_axes': packet[field]=['patient','document']
                elif field=='purpose': packet[field]='sealed_simulation'
                else: packet[field]+='-changed'
                with self.assertRaises(ValueError):
                    evaluate_reference(packet,manifest,arms,commitment,reps=20,seed=42)

    def test_prediction_commitment_binds_bytes_and_reference_manifest(self):
        packet, arms=load(); manifest=freeze_reference(packet); commitment=freeze_predictions(arms,manifest)
        arms['candidate']['case_negative']['status']='refused'
        with self.assertRaises(ValueError): evaluate_reference(packet,manifest,arms,commitment)
        packet2, arms2=load(); packet2['version']='2'; manifest2=freeze_reference(packet2)
        with self.assertRaises(ValueError): evaluate_reference(packet2,manifest2,arms2,commitment)

    def test_manifest_tampering_does_not_authorize_scoring(self):
        for which in ('reference','prediction'):
            packet,arms=load(); manifest=freeze_reference(packet); commitment=freeze_predictions(arms,manifest)
            target=manifest if which=='reference' else commitment
            self.assertIsInstance(target,dict)
            target['clinical_use_authorized']=True
            with self.assertRaises(ValueError): evaluate_reference(packet,manifest,arms,commitment)

    def test_pending_or_conflicting_reference_blocks_selected_cohort(self):
        for state in ('pending','conflicting'):
            packet,arms=load(); packet['cases'][0]['adjudication']['state']=state
            with self.assertRaises(ValueError): run(packet,arms)

    def test_unselected_pending_reference_does_not_silently_join_development(self):
        packet,arms=load();packet['cases'][-1]['adjudication']['state']='pending'
        got=run(packet,arms)
        self.assertEqual(got['metrics']['arms']['baseline']['denominators']['eligible_cases'],7)
        with self.assertRaises(ValueError): run(packet,{'baseline':{},'candidate':{}},partition='evaluation')

    def test_sealed_simulation_is_explicit_and_preserves_pending_governance(self):
        packet,_=load();packet['purpose']='sealed_simulation'
        case=packet['cases'][-1]
        arms={name:{case['id']:{'status':'accepted','instances':copy.deepcopy(case['reference']['instances']),'evidence':copy.deepcopy(case['evidence'])}} for name in ('baseline','candidate')}
        result=run(packet,arms,partition='evaluation')
        self.assertIs(result['clinical_use_authorized'],False)
        self.assertEqual(result['metrics']['arms']['baseline']['denominators']['eligible_cases'],1)
        self.assertEqual(packet['governance']['human_qualification'],'pending')

    def test_invalid_packets_fail_closed_before_metrics(self):
        mutations = {
            'missing_reference': lambda p: p['cases'][0].pop('reference'),
            'duplicate_case': lambda p: p['cases'].append(copy.deepcopy(p['cases'][0])),
            'duplicate_document': lambda p: p['documents'].append(copy.deepcopy(p['documents'][0])),
            'missing_document': lambda p: p['documents'].pop(0),
            'source_hash': lambda p: p['documents'][0].update(sha256='0'*64),
            'quote': lambda p: p['cases'][0]['evidence']['instance_en_positive_0'][0].update(quote='invented'),
            'offset_bool': lambda p: p['cases'][0]['evidence']['instance_en_positive_0'][0].update(start=True),
            'offset_past_end': lambda p: p['cases'][0]['evidence']['instance_en_positive_0'][0].update(end=999999),
            'wrong_document': lambda p: p['cases'][0]['evidence']['instance_en_positive_0'][0].update(document_id='doc_ko_positive_0'),
            'missing_anchor': lambda p: p['cases'][0]['evidence'].clear(),
            'one_reviewer': lambda p: p['cases'][0]['annotations'].pop(),
            'same_reviewer': lambda p: p['cases'][0]['annotations'][1].update(reviewer_id='synthetic_reviewer_A'),
            'reviewer_adjudicates': lambda p: p['cases'][0]['adjudication'].update(reviewer_id='synthetic_reviewer_A'),
            'review_disagrees': lambda p: p['cases'][0]['annotations'][0].update(reference_sha256='0'*64),
            'nonindependent': lambda p: p['cases'][0]['annotations'][0].update(independent=False),
            'fabricated_human': lambda p: p['cases'][0]['annotations'][0].update(origin='human_clinical'),
            'clinical_authorized': lambda p: p['governance'].update(clinical_use_authorized=True),
            'human_qualified': lambda p: p['governance'].update(human_qualification='verified'),
            'study_authorized': lambda p: p['governance'].update(study_authorization='authorized'),
            'missing_required_axis': lambda p: p.update(partition_axes=['site','template']),
        }
        for name, mutate in mutations.items():
            with self.subTest(reason=name):
                packet,arms=load();mutate(packet)
                with self.assertRaises(ValueError):run(packet,arms)

    def test_negative_reference_requires_complete_sources(self):
        packet,arms=load()
        next(d for d in packet['documents'] if d['id']=='doc_negative_0')['completeness']='incomplete'
        with self.assertRaises(ValueError):run(packet,arms)

    def test_duplicate_normalized_negative_source_is_rejected(self):
        packet,arms=load();negative=next(d for d in packet['documents'] if d['id']=='doc_negative_0')
        other=packet['documents'][-1];other['text']='  '+negative['text'].upper().replace(' ','  ')+'  '
        other['sha256']=hashlib.sha256(other['text'].encode()).hexdigest()
        # Make both cases negative so altered positive evidence cannot mask this check.
        case=packet['cases'][-1];case['reference']['instances']=[];case['evidence']={};resign(case)
        with self.assertRaises(ValueError):run(packet,arms)

    def test_declared_partition_axes_are_enforced(self):
        for axis in ('patient','document','site','template'):
            packet,arms=load();dev=packet['cases'][0];ev=packet['cases'][-1]
            if axis=='patient':ev['patient_group']=dev['patient_group'];ev['reference']['patient_group']=dev['patient_group'];resign(ev)
            elif axis=='document':packet['documents'][-1]['document_group']=packet['documents'][0]['document_group']
            elif axis=='site':packet['documents'][-1]['site']=packet['documents'][0]['site']
            else:ev['template_family']=dev['template_family']
            with self.subTest(axis=axis),self.assertRaises(ValueError):run(packet,arms)

    def test_same_source_patient_cannot_claim_two_patient_groups(self):
        packet,arms=load();a=packet['cases'][0];b=packet['cases'][-1]
        da=packet['documents'][0];db=packet['documents'][-1]
        for key in ('site','source','patient'):db[key]=da[key]
        b['reference']['instances'][0]['patient']=da['patient'];resign(b)
        # Remove optional site axis to isolate patient ownership validation.
        packet['partition_axes']=['patient','document']
        with self.assertRaises(ValueError):run(packet,arms)


if __name__=='__main__':unittest.main()
