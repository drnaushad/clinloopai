"""Independent exact-source adversarial check found during T17 diff review."""
import pytest
from src.clinloop_engine.safe_clinical_text import extract_safe_clinical_text
from src.clinloop_engine.source_envelope import SourceEnvelope, sha, canonical
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.long_document import plan_document


def test_safe_original_cannot_bind_an_added_unparsed_native_unit():
    raw = b'<p>Exact original source.</p>'
    source = SourceIdentity('synthetic', 't17-independent')
    envelope = SourceEnvelope.from_extraction(raw, extract_safe_clinical_text(raw, 'html'),
                                               source, synthetic_only=True)
    manifest, blobs = envelope.manifest(), dict(envelope._blobs)
    extra = b'Synthetic extra clinical plan absent from original source.'
    blobs[sha(extra)] = extra
    rep = dict(manifest['representations'][0])
    rep.update(page=2, blob_sha256=sha(extra))
    rep.pop('id')
    rep['id'] = sha(canonical([manifest['source'], manifest['patient'],
                              manifest['original']['sha256'], rep]).encode())
    manifest['representations'].append(rep)
    unit = dict(manifest['units'][0]); unit['number'] = 2
    manifest['units'].append(unit)
    forged = SourceEnvelope._make(manifest, blobs)
    with pytest.raises(ValueError):
        plan_document(forged)
