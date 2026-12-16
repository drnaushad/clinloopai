"""Run each targeted mutation in a fresh interpreter. No edits to the checkout."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
CONTEXT = 'tests/test_adaptive_context_safety.py'
SUPPORT = 'tests/test_sampling_support_safety.py'
MUTATIONS = {
    'ignore_finding_episode': ('adaptive_hybrid', 'for link in links)', 'for link in [o.episode])',
                               CONTEXT, 'finding_episode_conflicts'),
    'normalize_bad_offset': ('clinical_identity', '[0-5]\\d|14:00', '[0-9]\\d|14:00',
                             CONTEXT, 'invalid_timezone_minutes'),
    'ignore_clipped_context': ('clinical_coverage', 'and completion_veto(original_text)', 'and False',
                               'qualification/sampling_safety/test_clip_scope.py', 'fragment'),
    'ignore_linked_correction': ('clinical_coverage', 'if completion_veto(text):', 'if False:',
                                 SUPPORT, 'unreconciled_evidence'),
    'ignore_explicit_episode': ('clinical_coverage', "if reference.resource_type=='EpisodeOfCare' and",
                                'if False and', SUPPORT, 'unreconciled_evidence'),
    'ignore_downstream_conflict': ('clinical_coverage',
        'facts+=_contradiction_check(p,ctx,o.patient,_candidate_targets(p,ctx,o.patient))',
        'pass', SUPPORT, 'downstream_claim'),
    'ignore_procedure_note': ('fhir_ingest', ' or procedure_notes_veto(r)', '',
                              SUPPORT, 'procedure_note_veto'),
    'ignore_negative_korean': ('breast_semantics', '미(?:시행|완료|실시)', '미(?:시행|완료)',
                                SUPPORT, 'negative_note_survives'),
}


def probe(key):
    import importlib
    import pytest
    sys.path.insert(0, str(ROOT))
    module_name, before, after, tests, selection = MUTATIONS[key]
    module = importlib.import_module('src.clinloop_engine.' + module_name)
    text = Path(module.__file__).read_text()
    assert text.count(before) == 1
    exec(compile(text.replace(before, after), module.__file__, 'exec'), vars(module))
    return pytest.main(['-q', '-p', 'no:cacheprovider', '--tb=short', tests, '-k', selection])


def run():
    survivors = []
    for key in MUTATIONS:
        result = subprocess.run([sys.executable, '-B', __file__, key], cwd=ROOT,
                                capture_output=True, text=True, timeout=45)
        if result.returncode == 0:
            outcome = 'survived'
            survivors.append(key)
        elif result.returncode == 1 and ('AssertionError' in result.stdout or 'E   assert ' in result.stdout) and 'ERROR ' not in result.stdout:
            outcome = 'killed'
        else:
            raise RuntimeError((key, result.stdout[-900:], result.stderr[-300:]))
        print(json.dumps({'mutation': key, 'outcome': outcome,
                          'pytest': result.stdout.splitlines()[-1]}), flush=True)
    if survivors:
        raise RuntimeError(survivors)


if __name__ == '__main__':
    if len(sys.argv) > 1:
        sys.exit(probe(sys.argv[1]))
    run()
