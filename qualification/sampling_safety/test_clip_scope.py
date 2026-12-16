"""Distinguish an ambiguous fragment from explicit contradictory source text."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tests'))
from test_sampling_support_safety import assess


def test_fragment_requires_reconciliation_before_attributing_a_contradiction():
    text = 'Sampling evidence. Second procedure was not performed.'
    partial = assess(text=text, quote='Sampling evidence.')
    assert partial.status == 'unresolved'
    assert not partial.covered_mentions
    direct = assess(text='Breast biopsy was not performed.')
    assert direct.status == 'conflicting'
    assert not direct.covered_mentions
