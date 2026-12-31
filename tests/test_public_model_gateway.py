"""Public gateway boundaries; fixed synthetic inputs and a fake model only."""
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from src.clinloop_engine import public_model_gateway as g


class TestPublicModelGateway(unittest.TestCase):
    def setUp(self):
        available = patch.object(g, 'installed_model_names', return_value=set(g.PUBLIC_MODELS))
        available.start()
        self.addCleanup(available.stop)
        g._recent.clear()
        self.client = TestClient(g.app)
        self.case_id = g.reader.catalog()["cases"][0]["id"]
        self.path = f"/api/v1/demo/reports/{self.case_id}/live"

    def test_only_catalogue_routes_are_exposed(self):
        self.assertEqual(self.client.get('/api/v1/demo/reports').status_code, 200)
        for path in ['/api/tags', '/api/generate', '/api/v1/worklist', '/api/v1/fhir/check', '/docs', '/openapi.json']:
            self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.post('/api/v1/demo/reports/unknown/live').status_code, 404)

    def test_body_and_unapproved_origin_cannot_reach_model(self):
        with patch.object(g.reader, 'live_read') as model:
            self.assertEqual(self.client.post(self.path, json={'prompt':'Synthetic prompt'}).status_code, 400)
            self.assertEqual(self.client.post(self.path, headers={'Origin':'https://example.org'}).status_code, 403)
            model.assert_not_called()

    def test_global_quota_and_cors(self):
        with patch.dict('os.environ', {'CLINLOOP_PUBLIC_READS_PER_HOUR':'1'}), patch.object(g.reader, 'live_read', return_value={'available':True,'items':[]}):
            r = self.client.post(self.path, headers={'Origin':g.ORIGIN})
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.headers['access-control-allow-origin'], g.ORIGIN)
            self.assertEqual(self.client.post(self.path).status_code, 429)

    def test_failure_does_not_disclose_internal_error(self):
        with patch.object(g.reader, 'live_read', return_value={'available':False,'reason':'internal URL secret'}):
            r = self.client.post(self.path)
            self.assertEqual(r.status_code, 503)
            self.assertNotIn('secret', r.text)

    def test_all_models_are_listed_without_clinical_validation_claim(self):
        body = self.client.get('/api/v1/demo/models').json()
        import json
        from pathlib import Path
        configured = json.loads((Path(__file__).parents[1] / 'public-models.json').read_text())
        names = [m['name'] for m in body['models']]
        self.assertEqual(names, configured['models'])
        self.assertEqual(len(set(names)), 15)
        self.assertTrue({'exaone4.5:33b', 'medgemma2:e4b', 'qwen3.8:27b'}.issubset(names))
        self.assertFalse(body['validated_for_clinical_use'])

    def test_korean_reader_requires_exact_installation(self):
        with patch.object(g, 'installed_model_names', return_value={'exaone3.5:7.8b'}):
            response = self.client.post(self.path+'?model=exaone4.5%3A33b')
            self.assertEqual(response.status_code, 503)
            self.assertFalse(g._recent)
        with patch('src.clinloop_engine.local_llm_engine.generate_clinical_text') as generate:
            g.model_adapter('exaone4.5:33b')('Synthetic report', 'Research')
            self.assertEqual(generate.call_args.kwargs['model'], 'exaone4.5:33b')

    def test_medllama_default_and_explicit_models(self):
        import json
        from pathlib import Path
        config = json.loads((Path(__file__).parents[1] / 'public-models.json').read_text())
        self.assertEqual(config['model'], 'medllama2:latest')
        for name in [None, *config['models']]:
            with self.subTest(name=name), patch.object(g, 'model_adapter', return_value='fake') as adapter, patch.object(g.reader, 'live_read', return_value={'available': True, 'items': []}):
                g._recent.clear()
                response = self.client.post(self.path, params={'model': name} if name else {})
                self.assertEqual(response.status_code, 200)
                adapter.assert_called_once_with(name or config['model'])
        with patch.object(g, 'installed_model_names', return_value={'medgemma:27b'}):
            self.assertEqual(self.client.post(self.path).status_code, 503)

    def test_selected_model_is_passed_without_substitution(self):
        with patch.object(g, 'model_adapter', return_value='selected-adapter') as adapter, patch.object(g.reader, 'live_read', return_value={'available':True,'items':[]}) as read:
            self.assertEqual(self.client.post(self.path+'?model=exaone3.5%3A7.8b').status_code, 200)
            adapter.assert_called_once_with('exaone3.5:7.8b')
            self.assertEqual(read.call_args.kwargs['model'], 'selected-adapter')

    def test_arbitrary_or_missing_model_does_not_use_gpu_budget(self):
        self.assertEqual(self.client.post(self.path+'?model=unknown').status_code, 400)
        with patch.object(g, 'installed_model_names', return_value=set()):
            self.assertEqual(self.client.post(self.path+'?model=medgemma:4b').status_code, 503)
        self.assertEqual(len(g._recent), 0)

    def test_adapter_uses_requested_model_and_shared_verification_prompt(self):
        with patch('src.clinloop_engine.local_llm_engine.generate_clinical_text', return_value={'text':'{}','model':'exaone3.5:7.8b'}) as generate:
            call = g.model_adapter('exaone3.5:7.8b')
            call('Synthetic report prompt', 'Quoted evidence only')
            self.assertEqual(generate.call_args.kwargs['model'], 'exaone3.5:7.8b')
            self.assertEqual(generate.call_args.kwargs['system_prompt'], 'Quoted evidence only')

    def test_live_evidence_and_incomplete_warning(self):
        import json
        lines = [x for x in g.reader.case('M008')['text'].splitlines() if x.strip()]
        finding = next(x for x in lines if 'Lt convexity acute' in x)
        response = {'model': 'exaone4.5:33b', 'done': True, 'done_reason': 'stop',
                    'text': json.dumps({'items': [
                        {'category': 'critical_finding', 'span_id': lines.index(finding)+1},
                        {'category': 'specialist_referral', 'span_id': len(lines)}]})}
        with patch('src.clinloop_engine.local_llm_engine.generate_clinical_text',
                   return_value=response) as generate, patch.object(g.reader, '_recent', g.reader._recent.copy()):
            r = self.client.post('/api/v1/demo/reports/M008/live?model=exaone4.5%3A33b',
                                 headers={'cf-connecting-ip':'192.0.2.34'})
            self.assertEqual(r.status_code, 200)
            schema = generate.call_args.kwargs['output_schema']
            self.assertIn('span_id', schema['properties']['items']['items']['required'])
            data = r.json()
            self.assertTrue(data['verification_incomplete'])
            self.assertFalse(data['clinical_use_authorized'])
            self.assertEqual(data['prompt_version'], 'catalogue-instances-v9.1')
            self.assertEqual(data['verification_version'], 'section-anchors-v2')
            self.assertEqual(data['selection_version'], 'catalogue-source-pairs-v1')
            self.assertEqual(data['dropped'], 1)
            self.assertEqual([i['quote'] for i in data['items']], [finding])

    def test_live_separate_findings(self):
        sample = dict(g.reader.case('M008'), text='Left pneumothorax.\nRight pneumothorax.')
        answer = {'model':'exaone4.5:33b','text':'{"items":[{"category":"critical_finding","span_id":1},{"category":"critical_finding","span_id":2}]}'}
        with patch.object(g.reader, 'case', return_value=sample), patch('src.clinloop_engine.local_llm_engine.generate_clinical_text', return_value=answer) as generate:
            r=self.client.post(self.path+'?model=exaone4.5%3A33b',headers={'cf-connecting-ip':'192.0.2.71'})
            self.assertEqual(r.status_code,200)
            self.assertEqual(generate.call_count,1)
            data=r.json()
            self.assertEqual(len(set(it['mention_id'] for it in data['items'])),2)
            self.assertFalse(data['authorizes_closure'])
            self.assertTrue(all(it['human_review_required'] for it in data['items']))
