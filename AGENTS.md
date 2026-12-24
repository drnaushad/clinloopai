# 24 December 2026 · Research checkpoint

[Publication review](publication/README.md) · [P0–P3 evidence and unresolved gates](publication/ROADMAP.md). Synthetic experiments only. No clinical authorization, independent external validation or Nature submission. Earlier dated sections remain historical.

For evidence replay use the local clinloop-replay skill. For manuscript and readiness audits use clinloop-publication. Keep study/ and experiments_collab/ frozen. Run bash publication/reproduce.sh in place of the in-tree benchmark when retaining evidence. Keep private material outside the checkout and use only public terms in literature queries.

# ClinLoop AI — Antigravity Agent Guidelines & Rules

## 1. Project Overview
- **Project Name**: ClinLoop AI (설명가능 AI 기반 미완결 진료루프 탐지·종결 지원 플랫폼)
- **Team**: ClinLoop AI
- **Core Mission**: Closed-loop clinical safety monitoring. ClinLoop AI does not diagnose disease; it tracks clinical obligations (abnormal lab results, incidental radiological findings, medication reconciliation, and referrals) across time to prevent diagnostic delays and open-loop patient harm.

---

## 2. Directory Structure Conventions
```
ClinLoop_Project/
├── AGENTS.md                          # Persistent instructions and guidelines for AI agents
├── requirements.txt                   # Python project dependencies
├── .gitignore                         # Git ignore rules (data, checkpoints, caches)
├── src/                               # Core engine & API entrypoints
│   ├── data_loader.py                 # Dataset loading & trajectory preprocessing interface
│   ├── model.py                       # High-level ClinLoop AI model interface
│   ├── run_benchmark.py               # Benchmark runner against baselines
│   └── clinloop_engine/               # Neuro-symbolic core modules
│       ├── clinical_ontology.py       # Clinical event & obligation definitions
│       ├── temporal_hypergraph.py     # Temporal Clinical Obligation Graph (TCOG)
│       ├── safety_clock.py            # Clinical urgency & deadline timers
│       ├── risk_scorer.py             # Multi-factor risk scoring engine
│       ├── loop_detector.py           # Open-loop detection & status resolution
│       ├── data_generator.py          # Synthetic clinical trajectory generator
│       ├── baselines.py               # EMR inbox alert & naive LLM baselines
│       ├── benchmark.py               # Metrics & benchmark evaluation suite
│       └── visualizer.py              # Performance plots & confusion matrix generation
├── tests/                             # Automated test suite
│   └── test_clinloop.py               # Unit & integration tests
├── data/                              # Data directory (synthetic data, gitignored)
└── results/                           # Benchmark charts and evaluation outputs
```

---

## 3. Technology Stack & Coding Standards
- **Python**: Version >= 3.10.
- **Core Libraries**: `numpy`, `pandas`, `scikit-learn`, `networkx`, `matplotlib`, `seaborn`, `scipy`.
- **Package Management**: Use `pip install -r requirements.txt`.
- **Code Style**:
  - Maintain type hints (`from typing import List, Dict, Optional, Tuple`).
  - Keep docstrings informative with clinical and technical context.
  - Ensure all synthetic data generation uses explicit random seeds (`random_state=42`) for full reproducibility.
- **Testing**:
  - Run tests with: `pytest tests/` or `python -m unittest discover -s tests`.
  - Always verify that benchmarks run cleanly with: `python src/run_benchmark.py`.

---

## 4. Agent Workflow Rules
- **Do Not Duplicate**: Check existing files in `src/clinloop_engine/` and `docs/` before generating new code or documents.
- **Data Protection**: Never output sensitive patient data or commit raw clinical datasets to source control.
- **Explainability**: Prioritize transparent, rule-grounded, audit-ready reasoning over black-box predictions.

---

## 5. Safety Rules for Code Changes
- **No patient data in logs or errors**: log types and counts, never names, identifiers, report text or values. Error responses stay generic; details go to the server log.
- **Record every read and write of patient data**: new endpoints that return or process identifiable data call the access recorder (`access_recorder` in `clinical_api.py`); state changes go through `LoopStore` so they reach the hash-chained audit log.
- **Clinical logic needs a clinician reviewer**: changes to `clinical_ontology.py`, `radiology.py`, `fhir_ingest.py`, `motifs.py`, `guideline_reports.py`, `note_reader.py`, `ecg.py` or the outreach code are drafts until a clinician has reviewed them line by line. Add a test for each behaviour changed.
- **Fail toward a human**: when the code cannot tell whether a follow-up happened, leave the loop open for review rather than closing it.
- **Dependencies**: change the range in `requirements*.txt`, regenerate `requirements.lock`, run the full test suite.
- See `docs/PRODUCTION_READINESS.md` for the design decisions these rules protect.
