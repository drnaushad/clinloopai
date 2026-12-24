# 24 December 2026 · Research checkpoint

[Publication review](publication/README.md) · [P0–P3 evidence and unresolved gates](publication/ROADMAP.md). Synthetic experiments only. No clinical authorization, independent external validation or Nature submission. Earlier dated sections remain historical.

> **T19B synthetic research candidate:** scoped text/HTML/RTF uploads, original evidence, local context preparation, FHIR research ingestion, patient counts and queued local jobs are now available only through explicit T18 grants. No model inference, unsupported Epic transport, imaging/OCR, emergency access or clinical activation is enabled. Eleven exclusion proposals remain pending human release decisions. See [T19B architecture/scope](docs/ADR_T19B_AUTHORIZED_SOURCES.md).

> **T19 isolated research checkpoint:** the default `src.clinloop_engine.api:app` now denies patient-data requests unless a trusted T18 policy/verifier is explicitly bound through `authorized_api.create_app`. No legacy workers, static root or broad patient endpoints are mounted. The scoped `/api/v2/sources/{source}/patients/{patient}/…` routes and unavailable features are documented in [the T19 ADR](docs/ADR_T19_END_TO_END_AUTHORIZATION.md). Earlier setup/API examples below are historical; they do not reactivate the legacy service. This checkpoint is not deployed or authorized for real patient use. Public fixed synthetic demo packages remain separate.

> **Research preview — 2026-10-27.research2.** Prepared for synthetic-data software evaluation with independent human review deferred. This includes unreviewed clinical safety corrections and offline ML comparators. It does not authorize patient care. All 23 source-review decisions remain pending; no clinician signatures or runtime approvals have been created. See [the review checklist](docs/reviews/CLINICAL_ML_DRAFT_20261026.md) and [GMLP evidence gaps](docs/reviews/gmlp-gap-assessment-20261027.json).

<img src="icons/logo.svg" width="72" alt="ClinLoop logo: the rod of Asclepius inside a loop closed by an arrow">

# ClinLoop AI — Closed-Loop Clinical Safety Monitoring

## Recovery candidate and evidence review (29 October 2026)

The [candidate evidence review](docs/reviews/EVIDENCE_REVIEW_20261029.md) distinguishes software checks, synthetic experiments and pending clinical validation, and sets out the reference-data and human-review gates. The public research preview does not establish clinical utility or approval. Local source changes are drafts until their exact source and applicable clinical rules receive independent review. Dataset loaders now require an existing nonempty dataset and explicit reference statuses; call `ClinicalDataLoader.generate(...)` explicitly to create synthetic examples. Validation CSV/result outputs are private and refuse to replace an existing output: choose a new study path.

## Personal model workspace (research preview, not a clinical release)

[Personal workspace](https://clinloopai.app/private.html) provides a separate browser-to-Ollama workspace. Each visitor supplies their own
loopback endpoint; the page never calls the shared ClinLoop API, forwards browser credentials,
or stores a conversation in browser storage. It clears page content on disconnect, navigation
and ten minutes of inactivity. Current text is visible on the unlocked screen; clearing is not
secure erasure from device memory. The hospital API remains a shared hospital workspace: this
preview does not add per-user tenancy or change that API's permissions.

Use synthetic text only. Each user must run an Ollama instance they control, disable cloud
features (`OLLAMA_NO_CLOUD=1`), allow the exact page origin using `OLLAMA_ORIGINS`, and permit
browser local-network access where supported. Keep Ollama bound to loopback. For a private
Ubuntu model server, forward its Ollama port to laptop loopback with SSH. Do not expose an
unauthenticated Ollama port publicly or restart another user's service. Existing services need
their own administrator-managed configuration; the page does not change it.

The transport rejects non-loopback URLs, redirects, known cloud-model aliases, uninspectable
models, unfinished or unexpected responses, and stale results after clearing. Local endpoint
location and model metadata do not prove network isolation. Model-server administrators,
extensions and compromised devices can still access data. The website delivers executable
code: using it requires trust in the published website and its delivery chain. Approval for
real patient processing and independent clinical validation remain separate requirements.

Run the synthetic isolation checks with `node tests/test_private_workspace.cjs` or the existing
Python test entry point. This preview is published separately from the unpublished clinical-safety
draft and does not change clinical rules, hospital data, or model-server settings.

> 설명가능 AI 기반 미완결 진료루프 탐지·종결 지원 플랫폼
> **Try it:** [https://clinloopai.app](https://clinloopai.app) works on any phone, tablet or computer, with
> no sign-up and no install.
> - **The whole app:** [worklist](https://clinloopai.app/worklist), [patient graph](https://clinloopai.app/patient),
>   [quality](https://clinloopai.app/quality), [rule sign-off](https://clinloopai.app/governance) and
>   [imaging](https://clinloopai.app/imaging).
> - **Recorded evaluation:** [validation evidence](https://clinloopai.app/validation) separates
>   synthetic checks, local dataset processing and pending clinical reference reviews.
> - **International deployment:** [prepare a settings-only plan](https://clinloopai.app/deployment)
>   for a country, report language, time zone and report types. The planner lists missing validation
>   and institutional reviews; it does not activate clinical features or establish approval.
> - **The data:** synthetic patients only, read-only.
> - **Public website:** the clinical pages serve a pre-computed synthetic snapshot from a global CDN.
>   The live report reader uses a separate, rate-limited gateway to local models for fixed synthetic
>   examples only; its current HTTPS tunnel is temporary. To act on loops (acknowledge, close, upload), run your own server
>   ([public demo](#try-the-full-app-public-demo) or a hospital install).
> - **Devices:** every page was checked at the screen sizes of iPhone SE, iPhone 14 Pro Max, Galaxy S9+,
>   Pixel 7, iPad (portrait and landscape) and laptop or desktop screens 1024–1920 pixels wide, with no
>   sideways scrolling and no errors. The checks ran in Chromium with each device's size and touch
>   settings; the pages use only standard web features, so they also suit Safari, Firefox and Edge on
>   Android, iOS, Windows, macOS or Linux (e.g. Ubuntu). On Android or iPhone, "Add to Home screen"
>   installs it like an app.
> - **A hospital server, many users:** each person signs in with their own token and role. In a test, 30
>   clinicians working at once (1,200 requests: reading, acknowledging, assigning) got no errors, and the
>   tamper-evident audit trail stayed intact. A single request takes 2–20 ms.

ClinLoop AI tracks **clinical obligations**, not diagnoses. Examples: an abnormal lab that must be
communicated, an incidental lung nodule that needs a follow-up CT, a warfarin dose change that needs
an INR recheck, a referral that needs a visit. When a required follow-up does not happen within its
guideline window, ClinLoop flags the **open loop**, scores its risk, and explains why. It does this
with transparent, rule-grounded logic and an audit trail.

> **Clinical-use edition (core profile, the default).** ClinLoop is built for use in a hospital as
> decision support that a clinician checks: it tracks follow-up obligations already in the record and
> states the basis of every alert. Research features (image models, model second reader, language-model
> suggestions) are locked off unless `CLINLOOP_PROFILE=research` is set on purpose.
>
> **Before patient care** at a hospital: local validation on its own records (Stage 1–2,
> [`docs/regulatory/CLINICAL_EVALUATION_PLAN.md`](docs/regulatory/CLINICAL_EVALUATION_PLAN.md)),
> specialist sign-off of each rule, and confirmation of device status with MFDS (non-device CDS is
> proposed in [`docs/regulatory/REGULATORY_ASSESSMENT.md`](docs/regulatory/REGULATORY_ASSESSMENT.md)).
> This repository and its public demo use **synthetic** data only. See [Implementation status](#implementation-status).

---

## How it works

```
 Hospital FHIR R4 ──► FHIR sync / adapter ──► Detection engine ──────────────► Loop registry ──► Clinician worklist
 server (read-only)   (changed patients →     Temporal Hypergraph → Safety      (owner, ack,      (ranked, evidence,
 or uploaded export    full history; status-   Clock → Risk Scorer: which        defer, close,     acknowledge / defer /
                       aware, evidence spans)  obligations are open, overdue,    escalation,       close / message patient)
                                               and how dangerous                 audit, feed alarm)        │
                                                                                                           ▼
                                                                  Patient outreach: draft → clinician approval → send
```

1. **Obligation rules** (`clinical_ontology.py`): 65 guideline-based rules, each with a trigger, its
   required follow-ups (all or any), a deadline, a severity, references and a Korean name. None is
   fit for patient care until a specialist signs it off (see **Governance** below). Example:
   `□(LAB_RESULT[abnormal_pap] → ◇≤30d COLPOSCOPY_REFERRAL)`.

   | Rules | Covers |
   | --- | --- |
   | R001–R016 | Abnormal labs, incidental lung nodules (Fleischner 2017, see below), cervical cytology, post-discharge cultures, anticoagulation and drug monitoring, referrals, pathology, post-MI and new heart failure |
   | R017–R022 (Wave 1) | Positive FIT → colonoscopy, BI-RADS 4/5 → biopsy, Lung-RADS 4A and 4B/4X, abnormal result after discharge, critical value → clinician notified within 1 hour |
   | R023–R029 (Wave 2) | Heart-failure discharge → visit ≤7 days; postpartum BP check after hypertensive disorder of pregnancy (≤72 h if severe); gestational diabetes → postpartum glucose test; HCV antibody → RNA; HCC surveillance imaging every 6 months for chronic HBV or cirrhosis; self-harm or psychiatric discharge → mental-health follow-up ≤7 days (clinician-handled only) |
   | R030–R033 | Follow-up CT / MRI / ultrasound / radiograph **recommended in the radiology report**, with the deadline taken from the report itself (30-day default when no interval is stated) |
   | R034–R036 | Lung-RADS 3 → 6-month LDCT; critical imaging finding (from the hospital-approved list) → documented clinician communication within its window; radiologist-recommended biopsy/FNA |
   | R037–R046 | ACR incidental findings without a written recommendation: adrenal nodule (1–4 cm → CT/MRI; ≥4 cm or with cancer → work-up), renal mass (solid/Bosniak III–IV → urology; IIF or indeterminate → CT/MRI), pancreatic cyst (size-based MRI; worrisome features → EUS), thyroid nodule on CT/MRI/PET (→ ultrasound), abdominal aortic aneurysm (diameter-based surveillance; ≥5.5 cm, ≥5.0 cm in women → vascular surgery); growing or suspicious lung nodule → work-up |
   | R047 | Imaging-AI finding (approved product or ClinLoop's model runner) that the radiology report does not address → radiologist review (1 day for critical findings, 7 days otherwise) |
   | R056 | The same lung nodule, linked across reports by lobe and size, measured ≥ 2 mm larger than before when the report does not say so (with volume-doubling time) → radiologist confirmation and work-up |
   | R057 | Critical imaging-AI finding (intracranial haemorrhage, pneumothorax, free air) on a study with no report yet → read the study now (60 minutes by default); closed by the study's first report |
   | R058 | Report item no rule tracked, found by the hospital's own model as a second reader (exact quote required) → clinician review; never opens or closes a clinical obligation itself |
   | R059 | ECG QTc ≥ 500 ms → review of QT-prolonging medicines and electrolytes, or a repeat ECG, within 24 h (AHA/ACCF 2010). AF found on an ECG also feeds the AF anticoagulation decision (R054) |
   | R060–R065 | Read by `guideline_reports.py`, each with the words or numbers that decided it: reactive HIV screen → supplemental test or HIV care ≤30 d (CDC 2014/2018); HBsAg positive → HBV DNA or hepatology ≤30 d (AASLD 2018; anti-HBs is immunity, not a trigger); IGRA positive or TST ≥10 mm → chest radiograph ≤30 d (ATS/IDSA/CDC 2017); colonoscopy and polyp pathology → surveillance colonoscopy at the USMSTF 2020 interval (poor prep 1 y, piecemeal ≥20 mm 6 mo, advanced findings 3 y; one obligation per colonoscopy; cancer goes to R009); echo severe aortic stenosis → cardiology/valve team ≤30 d (ACC/AHA 2020); new LVEF ≤40% → cardiology ≤30 d (AHA/ACC/HFSA 2022). Known HIV, hepatitis B or heart failure is not alerted again. Blind accuracy: [`docs/ACCURACY_EVALUATION.md`](docs/ACCURACY_EVALUATION.md#guideline-reports-r060r065) |
   | R052–R055 | Diagnostic patterns across events: iron-deficiency anaemia → GI investigation; creatinine rise (AKI warning) → repeat creatinine; atrial fibrillation with high CHA₂DS₂-VASc and no anticoagulant → anticoagulation decision; persistent microscopic haematuria → urology. See [`docs/DIAGNOSTIC_PATTERNS.md`](docs/DIAGNOSTIC_PATTERNS.md) |
   | R048–R051 | Plans written in clinicians' notes (English and Korean): repeat a lab test, imaging, a specialist referral, a follow-up visit. Each closes only on the matching event (same test, same modality and region, same specialty). Conditional, cancelled and already-done plans are not tracked |
2. **Temporal hypergraph** (`temporal_hypergraph.py`): builds one hyperedge per triggered rule and
   marks it `closed`, `open` or `delayed`.
3. **Safety clock** (`safety_clock.py`): converts elapsed time against the deadline into a time-risk
   score and a colour state.
4. **Risk scorer** (`risk_scorer.py`): combines the factors and can **abstain**
   (`needs_human_review`) when the data are too sparse.
5. **Loop detector** (`loop_detector.py`): runs the pipeline per patient and returns ranked
   detections with full explanations.
6. **FHIR adapter** (`fhir_ingest.py`): maps hospital FHIR R4 resources to events. FHIR status is
   preserved (a *booked* appointment is not a completed one), report text extraction is
   negation-aware and records its evidence span, and every event says how it was mapped.
   **Radiology reports** (`radiology.py`) are read in two steps: findings from each report, then
   obligations decided with the patient's context (age, sex, smoking status, cancer history,
   earlier reports):
   - *Fleischner 2017*: solid, part-solid and ground-glass; single or multiple; low or high risk
     (unknown risk is managed as high risk); stepped follow-up of a known nodule; growth → work-up;
     age < 35, cancer or immunocompromise → human review. Screening LDCT follows Lung-RADS instead.
   - *ACR incidental findings* (adrenal, renal/Bosniak, pancreatic cyst, thyroid/TI-RADS, aorta)
     when the radiologist wrote no recommendation; when they did, their recommendation is tracked.
   - *Body region*: a follow-up study closes a loop only if it covers the region asked for (an
     abdominal CT covers the adrenals; a head CT does not).
7. **FHIR sync** (`fhir_sync.py`): pulls from the hospital's FHIR server on a schedule. It finds
   patients whose records changed, then evaluates each one's full history, since an incremental
   pull alone would make earlier follow-ups look missing.
8. **Loop registry** (`loop_store.py`): remembers each loop's owner and workflow state, escalates
   unacknowledged overdue loops, computes the open-loop rate, keeps a hash-chained audit log, and
   **raises an alarm when the data feed goes silent**. A safety net fed by a dead interface shows an
   empty, reassuring worklist, which is worse than no safety net.
9. **Patient outreach** (`outreach.py`): diagnosis-free messages, sent only after clinician
   approval, through the hospital's own messaging integration. ClinLoop stores no contact details.

---

## Repository structure

```
clinloopai/
├── README.md                     # This file
├── AGENTS.md                     # Guidelines for AI coding agents working on this repo
├── requirements.txt              # Core Python dependencies (engine, benchmark, tests)
│
├── src/
│   ├── model.py                  # High-level API: ClinLoopModel.detect_loops() / explain()
│   ├── data_loader.py            # Load / generate / tabulate synthetic trajectories
│   ├── run_benchmark.py          # End-to-end benchmark entry point
│   ├── tests/test_noble_engine.py# Tests for counterfactual, outreach, BioMCP modules
│   ├── validation/chart_review.py# Stage 1 chart-review study toolkit (sampling, blinding, metrics)
│   ├── validation/report_validation.py # Report-level validation (blind labels → sensitivity / PPV)
│   └── clinloop_engine/
│       ├── clinical_ontology.py      # Event types, severities, obligation rules R001–R065
│       ├── temporal_hypergraph.py    # Dynamic Temporal Hypergraph (obligation matching)
│       ├── safety_clock.py           # SafetyClock (time risk) + background watchdog loop
│       ├── risk_scorer.py            # Multi-factor risk + abstention
│       ├── loop_detector.py          # Main detection pipeline
│       ├── data_generator.py         # Seeded synthetic scenario generator (seed 42)
│       ├── baselines.py              # Simulated EMR-inbox and LLM baselines
│       ├── benchmark.py              # Metrics (sens/spec/F1/AUROC/PR-AUC/alert burden)
│       ├── visualizer.py             # ROC / PR / bar / alert-fatigue figures
│       ├── fhir_ingest.py            # FHIR R4 → ClinLoop event adapter
│       ├── radiology.py              # Radiology reports: Fleischner, ACR incidental findings, regions, critical findings
│       ├── report_text.py            # Negation-aware report text helpers
│       ├── governance.py             # Specialist rule sign-off, critical-finding list approval, shadow mode
│       ├── imaging_fhir.py           # Imaging studies and imaging-AI findings as FHIR resources
│       ├── pacs_client.py            # PACS study labels over DICOMweb QIDO-RS (read-only, no pixels)
│       ├── ai_review.py              # Imaging AI: findings the report does not address (R047); critical findings on unread studies (R057)
│       ├── imaging_ai.py             # DICOM analysis: header safety checks, study record, imaging models
│       ├── document_reader.py        # Outside reports: PDF text and OCR (Korean/English)
│       ├── ct_organs.py              # CT series: organ segmentation (TotalSegmentator) and measurements
│       ├── imaging_api.py            # Imaging and outside-report endpoints
│       ├── patient_graph.py          # Patient knowledge graph from the temporal hypergraph
│       ├── note_reader.py            # Plans in clinicians' notes (EN/KO) → tracked follow-ups (R048–R051)
│       ├── motifs.py                 # Diagnostic patterns across events (R052–R056, incl. lesion tracking)
│       ├── rule_check.py             # Static check: every rule can fire and every loop can close
│       ├── config/guidelines.json    # Guideline registry: rules citing an outdated edition are flagged
│       ├── config/critical_findings.json # Example critical-finding list (each hospital approves its own)
│       ├── fhir_sync.py              # Scheduled read-only sync from a FHIR server
│       ├── outreach.py               # Patient messages: draft → approval → provider (outbox / webhook)
│       ├── literature.py             # Live PubMed / Europe PMC search and service health checks
│       ├── biomcp_client.py          # MCP client for the BioMCP server (stdio or streamable HTTP)
│       ├── loop_store.py             # SQLite loop registry, workflow, escalation, audit, open-loop rate
│       ├── clinical_api.py           # Pilot endpoints: ingest, worklist, actions, metrics
│       ├── auth.py                   # Bearer-token roles: viewer / navigator / clinician / admin
│       ├── demo.py                   # Public demo mode: synthetic seed, view-only token, no hospital links
│       ├── api.py                    # FastAPI backend (mounts clinical_api)
│       ├── biomcp_server.py          # Guideline lookup tools (MCP-style, static data)
│       ├── ehr_mcp_server.py         # Mock EHR connector (returns canned responses)
│       ├── pacs_mcp_server.py        # Mock PACS connector (returns canned responses)
│       ├── evidence_agent.py         # Routes context to BioMCP guideline tools
│       ├── patient_outreach_agent.py # Patient message drafting (via local LLM)
│       ├── local_llm_engine.py       # Ollama client (localhost:11434)
│       ├── phi_deidentifier.py       # Pseudonymisation + regex PHI scrubbing
│       ├── counterfactual_engine.py  # Fixed survival-trajectory examples per case
│       ├── compute.py                # Measured hardware (CPU/GPU) and where each part runs
│       ├── fhir_integration.py       # FHIR Task / Observation builders
│       ├── digital_signature.py      # HMAC signing of agent execution envelopes
│       ├── agent_execution.py        # Agent execution envelope (audit fields)
│       ├── causal_message.py         # Rule-based message-framing selector
│       ├── sdoh_monitor.py           # Equity (disparity ratio) monitor
│       └── safety/agent_guard.py     # Prompt-injection / unsafe-claim filters
│
├── tests/                        # Engine, FHIR, registry, API and chart-review tests
│
├── index.html, css/, js/         # Static web cockpit (served at clinloopai.app)
├── worklist.html                 # Clinician worklist (talks to the API)
├── governance.html               # Specialist rule sign-off and critical-finding list approval
├── imaging.html                  # Outside reports (PDF/OCR), DICOM analysis, CT organ measurement
├── patient.html                  # Patient knowledge graph: events, obligations, missing follow-ups
├── quality.html                  # Where follow-up breaks: bottlenecks, missing steps, equity gaps, workload
├── data/cases.json               # 5 curated synthetic demo cases used by the web cockpit
├── data/fhir_example_bundle.json # Synthetic FHIR R4 bundle: 7 patients, the main failure modes
├── requirements-api.txt          # API dependencies
├── requirements.lock             # Exact tested versions (Python 3.12), used by CI and the image
├── Dockerfile                    # On-premise image: API + worklist + cockpit + BioMCP
├── docker-compose.yml            # Full stack (API, BioMCP, optional Ollama)
├── render.yaml                   # One-click public demo (CLINLOOP_DEMO=1, synthetic data only)
├── install.sh                    # One-command hospital install
├── config.js                     # Tells the pages where the API is (rewritten by the container)
├── .github/workflows/            # Test → build → smoke-test → publish image to GHCR
├── manifest.json, sw.js, icons/  # PWA manifest and service worker
└── CNAME                         # Custom domain for static hosting
```

Generated at runtime (not committed): `data/synthetic/` (300 scenario JSON files), `results/`
(benchmark JSON and figures) and `data/clinloop.db` (the loop registry).

---

## Installation

### Hospitals: one command

On a Linux server with Docker:

```bash
curl -fsSL https://raw.githubusercontent.com/drnaushad/clinloopai/main/install.sh | bash
```

This installs into `~/clinloop`. It creates a private `.env` with a new admin token and signing
key, pulls the published images, and starts:
- the ClinLoop API, worklist and cockpit;
- BioMCP;
- a local LLM (Ollama with EXAONE 3.5).

When it finishes, open **http://localhost:8124/worklist** and sign in with the printed admin
token. Re-running the command updates to the latest image and keeps the existing `.env`.

| Option | Example |
| --- | --- |
| Install directory | `CLINLOOP_DIR=/opt/clinloop` |
| Skip the bundled LLM (Ollama already runs on this host) | `CLINLOOP_LLM=0` |
| Pin a released version | `CLINLOOP_VERSION=1.0.0` |

Pass options like this: `curl -fsSL …/install.sh | CLINLOOP_LLM=0 bash`.

Images are published automatically to `ghcr.io/drnaushad/clinloopai` for amd64 and arm64:
- `:latest` on every change to `main`;
- `:1.2.3` / `:1.2` for version tags.

The existing GitHub workflow runs `tests/` and `src/tests/`, builds the image and
smoke-tests it before publication (`.github/workflows/docker-publish.yml`).
Pull requests run the checks without publishing an image. Dependencies follow
`requirements.lock`; Korean/English Tesseract is installed for OCR checks.
JavaScript test launchers select TAP explicitly so summary checks remain stable
across Node versions.

The complete local release check also runs `test_clinloopai_suite.py`,
`test_audit_and_optout.py`, `python test_load_and_latency.py --requests 500
--workers 20` and `python src/run_benchmark.py`. The load check uses a temporary
synthetic database and an in-process API, verifying successful writes and audit
chains. It does not establish clinical accuracy or hospital capacity. The
proposed CI load gate and expanded workflow remain deferred because the server
publisher token does not have workflow scope; they are not active GitHub gates.

The public website is packaged with `python scripts/build_public_site.py
--output .public-site` after refreshing the synthetic snapshot with
`python scripts/build_static_demo.py`. Publish only that web artifact to the
dedicated GitHub Pages branch. It excludes source, tests, caches, databases and
recovery archives. See [30 October release notes](docs/releases/20261030.md).

For clinicians on the hospital network, put an HTTPS reverse proxy (e.g. nginx with the hospital
certificate) in front of port 8124 rather than exposing it over plain HTTP.

ClinLoop runs the **core profile** by default (`CLINLOOP_PROFILE=core`): only the follow-up tracking that the
[intended use](docs/regulatory/INTENDED_USE.md) covers. Research features (image models, the model
second reader, language-model suggestions) need `CLINLOOP_PROFILE=research` and are not for patient
care.

### Developers

**Requirements:** Python **3.10+** (tested on 3.13), `pip`, and git. A GPU is not required.

```bash
git clone https://github.com/drnaushad/clinloopai.git
cd clinloopai

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt    # core engine, benchmark, figures
pip install pytest                 # to run the test suite
```

### Optional extras

| Feature | Extra install |
| --- | --- |
| REST API, worklist, FHIR ingest | `pip install -r requirements-api.txt` |
| A GPU | **Not needed.** The rules engine runs on any CPU. An NVIDIA GPU only speeds up CT organ measurement (about 20 s to minutes per scan on a CPU, seconds on a GPU), and is used automatically when present (`CLINLOOP_CT_SEG_DEVICE=auto`). For Docker, build with a CUDA PyTorch: `--build-arg TORCH_INDEX=https://download.pytorch.org/whl/cu124` and run with `--gpus all`. `GET /api/v1/compute/status` reports what the server has |
| Local LLM (patient-message drafts) | Install [Ollama](https://ollama.com), then `./scripts/setup_local_llm.sh` (pulls `exaone3.5:7.8b`). Optional: `ollama pull medgemma:4b` (imaging VLM, ~6–8 GB) and `ollama pull medgemma:27b` (English report second reader, ~20 GB); research models, not medical devices (docs/IMAGING.md §6). Without it, messages use a fixed safe template |
| BioMCP | Included in `requirements-api.txt` (`biomcp-python`); ClinLoop starts it automatically |
| DICOM, outside-report PDFs | Included in `requirements-api.txt` (`pydicom`, `pdfplumber`) |
| OCR of scanned reports | `apt install tesseract-ocr tesseract-ocr-kor` (the Docker image includes it) |
| Research chest-X-ray model | `pip install torch torchxrayvision`, then `CLINLOOP_IMAGING_MODELS=txrv`; or build the image with `--build-arg WITH_IMAGING_AI=1`. Research use only |

---

## Running

Run every command from the **repository root**. The code imports modules as `src.…`.

### 1. Tests

```bash
python -m pytest tests/ src/tests/ -v
```

For the exact versions CI tests and the image ships, add `-c requirements.lock` to `pip install`
(Python 3.12). Install both `requirements.txt` and `requirements-api.txt` first: many tests import the API, PACS
and imaging modules, and the suite does not run without them.

`tests/test_clinloop.py` includes patient-safety regression tests. Each one pins a failure mode
that would silently drop a patient: a partially completed follow-up counted as closed, a cancelled
CT counted as done, an overdue critical alert downgraded, a wrong guideline window applied.

### 2. Benchmark

```bash
python src/run_benchmark.py
```

This script:
1. generates 300 seeded synthetic trajectories into `data/synthetic/`,
2. separates patient/duplicate groups into training and test partitions,
3. fits logistic regression, gradient-boosted trees and a two-hidden-layer neural network, then evaluates them and ClinLoop on the same held-out trajectories,
4. writes aggregate results and provenance to `results/benchmark_results.json`,
5. saves four figures, `results/fig1_roc_curves.png` … `fig4_alert_fatigue.png`.

It takes a few seconds.

### 3. Use the engine from Python

```python
from datetime import datetime
from src.model import get_model

model = get_model(evaluation_time=datetime(2026, 4, 1))   # pin "now" for reproducibility
events = [
    {"event_id": "E1", "patient_id": "P001", "event_type": "radiology_report",
     "timestamp": "2026-01-10T09:00:00",
     "details": {"finding": "incidental_pulmonary_nodule", "nodule_size_mm": 8.2}},
]
for det in model.detect_loops("P001", events, scenario_id="demo-1"):
    print(model.explain(det))
```

Valid `event_type` values are listed in `EventType` in `src/clinloop_engine/clinical_ontology.py`.
Give a rule's trigger condition explicitly with `details["condition"]` (for example
`"abnormal_cervical_cytology"`, `"anticoagulant_dose_change"`). Timestamps may be timezone-aware
(`+09:00`, `Z`) or naive; aware values are converted to UTC and naive values are treated as UTC.
Give each event a `status`: only follow-ups that actually happened close a loop. `cancelled`,
`no_show`, `scheduled`, `pending` and similar statuses do not.

### 4. Clinical pilot: API and worklist

```bash
pip install -r requirements-api.txt

# One token per person: token:user:role  (roles: viewer, navigator, clinician, admin)
export CLINLOOP_API_TOKENS="$(openssl rand -hex 16):dr.lee:admin,$(openssl rand -hex 16):nurse.park:navigator"
export CLINLOOP_SIGNING_KEY="$(openssl rand -hex 32)"
echo "$CLINLOOP_API_TOKENS"          # hand each person their token

uvicorn src.clinloop_engine.api:app --host 127.0.0.1 --port 8124      # API + docs at /docs
python3 -m http.server 8123 --bind 127.0.0.1                           # in a second terminal
```

Open <http://localhost:8123/worklist.html>, sign in with the admin token, and click **Load synthetic
FHIR example**. Seven synthetic patients are ingested and their open loops appear, most dangerous
first:
- a positive culture after discharge with no callback;
- a 12 mm nodule whose follow-up CT was a no-show;
- colon cancer on biopsy with no referral;
- a positive FIT with no colonoscopy.

The worklist opens in Korean or English, following the browser setting; the toggle switches
between them.

Several people can work on it at once:
- Sign in once per browser tab; the other pages sign in by themselves. **Sign out** forgets the token
  (for shared ward computers). When the ClinLoop server serves the pages, there is no address to type.
- The list refreshes itself every 30 seconds and when you return to the tab, so colleagues' actions
  appear without pressing Refresh. It never refreshes while you are typing or have a form or audit
  trail open.
- If a colleague acted on the same loop first, the server refuses the second action and the page
  says so, then shows the loop's current state; nothing is silently overwritten.
- Acknowledging an unassigned loop makes it yours. Assigning picks a person from the list of staff
  who can act on loops, so a typo cannot hand a loop to nobody. For each loop you can:
- acknowledge it, assign it (to yourself or someone else), and filter to **my loops**;
- defer it with a coded reason;
- close it with evidence;
- draft a diagnosis-free message to the patient, which a clinician approves (optionally editing it)
  before it is sent;
- record that a patient does not want messages: drafting and approval are then refused for that
  patient, and drafts already waiting are withdrawn.

When a preliminary report is followed by its final report (same accession number, or the same order,
and the same report code), the final report's loop takes over: its owner, acknowledgement and
deferral carry over, and the preliminary report's loop is marked "replaced by final report". If the
final report no longer contains a finding the preliminary one did, that loop stays on the worklist
for a clinician to confirm the change, because something may already have been done on the
preliminary read.

A banner at the top turns red when the data feed is silent or failing. Every action is written to
the audit trail, and every view of patient data (worklist, loop, patient graph, documents, uploads)
to the access log: who, when, from which address and which patients' data.

Ingesting a real FHIR export instead (admin token):

```bash
curl -X POST http://127.0.0.1:8124/api/v1/fhir/ingest \
     -H "Authorization: Bearer $ADMIN_TOKEN" -H "Content-Type: application/json" \
     --data @export_bundle.json
```

Key endpoints. Everything that reads patient data or changes anything needs a token. Public
without one: `/health`, `/rules`, `/evidence/{rule}`, `/connections/status`, `/compute/status`,
`/local-llm/status` (no addresses), `/mcp/tools`, the ethics and health-economics statements, and the
CDS Hooks discovery document.

| Endpoint | Role | Purpose |
| --- | --- | --- |
| `GET /api/v1/rules` | public | The rule library, with references and review status |
| `POST /api/v1/fhir/ingest` | admin | Map a FHIR Bundle, run the engine, record loops |
| `GET /api/v1/worklist` | viewer | Active loops, ranked |
| `POST /api/v1/loops/{key}/acknowledge` | navigator | Take ownership of the next step (an unassigned loop becomes yours) |
| `POST /api/v1/loops/{key}/assign` | clinician | Hand a loop to someone in `GET /api/v1/users` |
| `GET /api/v1/users` | clinician | Staff a loop can be assigned to (navigator and above; names and roles only) |
| `POST /api/v1/loops/{key}/defer` | navigator / clinician | Coded reason; clinical reasons need a clinician |
| `POST /api/v1/loops/{key}/close` | navigator | Requires evidence of the completed follow-up |
| `GET /api/v1/metrics/open-loop-rate?stratify_by=` | viewer | Quality measure by rule, language, age group, sex |
| `POST /api/v1/loops/{key}/outreach` | navigator | Draft a patient message (blocked for clinician-handled rules) |
| `POST /api/v1/outreach/{id}/decision` | clinician | Approve (optionally edited) and send, or reject |
| `GET /api/v1/feed/status` | viewer | Data feed `OK` / `STALE` / `FAILING` / `NEVER` |
| `POST /api/v1/fhir/sync` | admin | Run one sync from the configured FHIR server now |
| `GET /api/v1/governance/monitor` | viewer | Each rule's alert volume and dismissals; paused and flagged rules |
| `POST /api/v1/governance/rules/{id}/resume` | admin | Put a paused or flagged rule back in service, with a note |
| `GET /api/v1/fhir/check` | admin | Can ClinLoop log in and read each resource type? (HTTP outcomes only, no patient data) |
| `GET /.well-known/jwks.json` | public | ClinLoop's public key for SMART Backend Services (when a key is configured) |
| `GET /api/v1/biomcp/status` | viewer | BioMCP connection and the tools ClinLoop may call |
| `POST /api/v1/biomcp/call` | viewer | Call a read-only BioMCP tool (articles, trials, openFDA, genes, variants) |
| `GET /api/v1/audit/verify` | admin | Verify the audit hash chain |
| `GET /api/v1/access-log?patient_id=&actor=&since=` | admin | Who saw or processed which patients' data (reading it is recorded too) |
| `GET /api/v1/access-log/verify` | admin | Verify the access-log hash chain |
| `GET` / `PUT /api/v1/patients/{id}/outreach-preference` | viewer / navigator | Whether the patient opted out of messages; record an opt-out (with how they asked) or opt-in |
| `GET /api/v1/connections/status` | public | What is really connected, checked live (no hostnames, secrets or patient data) |
| `GET /api/v1/evidence/{rule_id}?source=pubmed\|europepmc` | public | Live literature for a rule (rule-level search terms only) |

Overdue loops nobody has acknowledged escalate automatically: owner → department lead → patient
safety officer. Each step waits a severity-specific grace period (1 hour for critical).

Without `CLINLOOP_API_TOKENS`, no local bearer account is created. Provision a strong unique
token through the protected service environment, or configure hospital single sign-on. Credentials
are never printed to logs. Existing explicitly configured accounts are unchanged. CORS is limited to the cockpit origins (`CLINLOOP_CORS_ORIGINS` overrides).

Configuration:

| Variable | Purpose | Default |
| --- | --- | --- |
| `CLINLOOP_API_TOKENS` | `token:user:role,…` | no local bearer account |
| `CLINLOOP_SIGNING_KEY` | Key for agent audit signatures | per-process random |
| `CLINLOOP_DB` | Loop registry (SQLite) | `data/clinloop.db` |
| `CLINLOOP_FHIR_BASE` | Hospital FHIR R4 server; enables background sync | sync off |
| `CLINLOOP_FHIR_CLIENT_ID` / `CLINLOOP_FHIR_PRIVATE_KEY` | SMART Backend Services login with ClinLoop's signed key (see [`docs/FHIR_CONNECTION.md`](docs/FHIR_CONNECTION.md)); `CLINLOOP_FHIR_CLIENT_SECRET` for sandboxes | — |
| `CLINLOOP_FHIR_TOKEN` | Static read-only bearer token, for test servers without SMART login | — |
| `CLINLOOP_FHIR_MODE` / `CLINLOOP_FHIR_GROUP_ID` | `bulk` reads the server through Bulk FHIR export (Epic and similar) for the given Group | `search` |
| `CLINLOOP_OIDC_ISSUER` / `CLINLOOP_OIDC_CLIENT_ID` | Hospital single sign-on (OpenID Connect); see `src/clinloop_engine/oidc.py` for audience, role claim and role map settings | off |
| `CLINLOOP_PROFILE` | `core` locks off every feature outside the intended use (image models, CT measurement, image scanning, imaging-AI comparison and triage, model second reader, language-model features) never opens R047, R057 or R058, and reports the one-hour critical-result rules R022 and R035 as a next-day documentation audit on the Quality page instead of live alerts; `research` leaves each to its own setting ([`docs/regulatory/`](docs/regulatory/README.md)). An unknown value counts as `core` | `core` |
| `CLINLOOP_SILENT_RUN` / `CLINLOOP_PILOT_REVIEWERS` | Silent-run pilot: nothing reaches clinical care; only the named review team sees loops ([`docs/PILOT_RUNBOOK.md`](docs/PILOT_RUNBOOK.md)) | off / any clinician |
| `CLINLOOP_MONITOR` | `0` makes the rule monitor report without pausing or flagging; thresholds via `CLINLOOP_MONITOR_*` | `1` |
| `CLINLOOP_FHIR_SYNC_MINUTES` / `CLINLOOP_FHIR_INITIAL_DAYS` | Sync interval / first-sync look-back | 15 / 365 |
| `CLINLOOP_CDS_CLIENTS` | EHRs trusted to call the CDS Hooks service: JSON list of `{"iss", "jwks_url"}` (or inline `"jwks"`) | none |
| `CLINLOOP_PUBLIC_URL` | ClinLoop's address as clinicians reach it, for links on EHR cards; also gives the CDS Hooks token audience when `CLINLOOP_CDS_AUDIENCE` is unset | none |
| `CLINLOOP_CDS_AUDIENCE` | Exact `aud` an EHR's CDS Hooks token must carry. Without it or `CLINLOOP_PUBLIC_URL`, signed EHR calls are refused | from `CLINLOOP_PUBLIC_URL` |
| `CLINLOOP_GUIDELINES` | Path to a hospital's own guideline/rule-parameter file | bundled file |
| `CLINLOOP_VLM_URL` / `CLINLOOP_VLM_TOKEN` / `CLINLOOP_VLM_TIMEOUT` | On-premises imaging model address, bearer token and timeout (s) | off / none / 120 |
| `CLINLOOP_PACS_MATCH_FHIR_ID` | Also match PACS PatientID against the FHIR id when the patient has no MRN. Only safe when the PACS uses FHIR ids | off |
| `CLINLOOP_CDS_MAX_CARDS` | Cards per chart before a summary card | 5 |
| `CLINLOOP_HISTORY_DAYS` | Obligations whose deadline passed more than this many days ago stay off the worklist (0 = keep all) | 365 |
| `CLINLOOP_FEED_MAX_SILENCE_HOURS` | Feed alarm threshold | 24 |
| `CLINLOOP_OUTREACH_PROVIDER` | `outbox` (local JSONL, nothing leaves the server) or `webhook` | `outbox` |
| `CLINLOOP_OUTREACH_WEBHOOK_URL` | Hospital integration endpoint for KakaoTalk/SMS delivery | — |
| `CLINLOOP_OUTBOX` | Outbox file path | `data/outbox.jsonl` |
| `CLINLOOP_CORS_ORIGINS` | Allowed browser origins | cockpit origins |
| `NCBI_API_KEY` | Optional NCBI key (10 instead of 3 PubMed requests/s) | — |
| `CLINLOOP_LITERATURE` | `off` disables all outbound PubMed / Europe PMC calls | on |
| `CLINLOOP_BIOMCP` | BioMCP on or off. A reference aid for rule reviewers, never an input to a loop; needs outbound internet | off in the `core` profile (set `1` to use), on in `research` (set `0` to stop) |
| `CLINLOOP_BIOMCP_URL` | BioMCP over streamable HTTP, e.g. `http://biomcp:8000/mcp` | stdio: runs `biomcp run` |
| `CLINLOOP_BIOMCP_COMMAND` | Command used for stdio BioMCP | `biomcp run` |
| `CLINLOOP_OLLAMA_URL` | Ollama address | `http://localhost:11434` |
| `CLINLOOP_LLM_MODEL` | Force a specific installed model | best installed (EXAONE 3.5 first) |
| `CLINLOOP_SECOND_READER_MODEL` | Model for the report second reader | `medgemma:27b` if installed, else the best installed |

One-off sync from the command line: `python -m src.clinloop_engine.fhir_sync --once`.

#### BioMCP and the local LLM

**BioMCP** is the open-source biomedical MCP server (PubMed/PubTator3, ClinicalTrials.gov, openFDA,
MyGene/MyVariant). ClinLoop connects to it as an MCP client: by default it launches `biomcp run`
over stdio, or it connects to `CLINLOOP_BIOMCP_URL` (streamable HTTP). Only read-only tools on an
allowlist can be called, and only rule-level search terms are sent. When BioMCP's upstream sources
are unreachable it returns an empty list; ClinLoop labels that explicitly so that "no results" is
never mistaken for "no evidence".

**The local LLM** is an Ollama server inside the hospital network. It drafts patient messages from
diagnosis-free facts, and a clinician approves every message. EXAONE 3.5 (Korean/English) is
preferred, any installed model is used as a fallback, and reasoning text from models such as
DeepSeek-R1 (`<think>…</think>`) is removed before anyone sees it.

Both appear in the Connections panel with their live status.

#### Inside the EHR: CDS Hooks

Clinicians should not need another website. ClinLoop is a CDS Hooks 2.0 service, the HL7 standard
EHRs such as Epic and Oracle Health use for decision-support cards. When a clinician opens a chart (the
`patient-view` hook), the patient's open follow-ups appear as cards.

**What a card shows:**
- what is missing, and how overdue it is;
- the record that started it, quoted;
- the rule;
- a link to that loop in the worklist.

**Safety:**
- **Read-only:** cards change nothing. Acting, deferring or closing with evidence happens in the worklist.
- **Shadow mode** (when on, see section 7): rules not yet signed off stay silent.
- **Limited:** at most 5 cards per chart, then one summary card.
- **Audited:** each display and each clinician response ("done elsewhere", "not indicated") goes into
  the audit log.

**To register it:**
1. Register `https://<clinloop>/cds-services` in the EHR's CDS Hooks configuration.
2. Set `CLINLOOP_CDS_CLIENTS` to the EHR's issuer and key-set URL. Only those EHRs are trusted.
   Each call's signed JWT is checked for issuer, audience, expiry and single use.
3. Set `CLINLOOP_PUBLIC_URL` so the card links open ClinLoop.

The patient ids the EHR sends must be the FHIR ids ClinLoop syncs.

```bash
curl https://<clinloop>/cds-services        # discovery: the patient-view service
```

#### Docker

`install.sh` (above) is the simplest route. By hand, next to a `.env` file that sets
`CLINLOOP_API_TOKENS` and `CLINLOOP_SIGNING_KEY`:

```bash
COMPOSE_PROFILES=llm docker compose up -d     # API + BioMCP + Ollama + model download
docker compose up -d                          # without the bundled LLM
```

The container serves the worklist and cockpit itself, at `http://localhost:8124/worklist`
and `http://localhost:8124/`. It is published on `127.0.0.1` only; BioMCP and Ollama stay inside
the compose network. For an NVIDIA GPU, uncomment the `deploy` block of the `ollama` service.

Single container, API and UI only:

```bash
docker run -p 127.0.0.1:8124:8124 -v clinloop-data:/var/lib/clinloop \
  -e CLINLOOP_API_TOKENS -e CLINLOOP_SIGNING_KEY -e CLINLOOP_ENFORCE_SIGNOFF=1 \
  ghcr.io/drnaushad/clinloopai:latest
```

Build locally instead of pulling: `docker build -t ghcr.io/drnaushad/clinloopai:latest .`

`/api/v1/agent/safety-clock/status` reports the background watchdog over the cockpit demo cases.

#### Try the full app (public demo)

**On the website (read-only):** https://clinloopai.app. The clinical pages read `demo/api/`, a snapshot of
the demo server's answers that `scripts/build_static_demo.py` builds from the synthetic patients:

```bash
python scripts/build_static_demo.py
```

`js/demo.js` answers the pages' requests from those files when no server is present.

**Practice mode (on by default on the website).** Every step of the clinical workflow works on the synthetic
patients:
- acknowledge, assign, defer (with a reason) and close (with evidence) a loop;
- draft a patient message and approve or reject it (nothing is ever sent);
- record a patient's messaging opt-out;
- sign off a rule;
- judge the model second reader's suggestions (three practice examples).

The same rules as the server apply. For example, an urgent real miss needs a safety referral, a loop
cannot be acknowledged twice, and closing needs evidence. Each action appears in the loop's audit
trail.

Changes are kept **only in this browser** (local storage) and are never sent anywhere.
The public website does not display the practice banner, snapshot date, reset button or read-only toggle.

Data import, imaging upload, pilot sampling and approving the critical-finding list need a real server
and say so.

**With your own server (read-only, live engine):**

Demo mode lets anyone use every page through a link, with no risk to real patients:

- **Synthetic data only:** 37 synthetic patients from `data/fhir_example_bundle.json` and
  `data/radiology_test_bundle.json`, loaded into an in-memory database that resets on every restart.
- **View-only token:** a published token, `clinloop-public-demo-viewer`, with the viewer role. The pages
  fill it in and sign in by themselves. It cannot upload reports or images, ingest data, or change a loop.
- **No hospital connections:** FHIR sync, PACS scanning and the second reader are switched off, even if
  their settings are present.
- **Clearly marked:** every page shows a "synthetic patients only" banner.

One command:

```bash
docker run -p 8124:8124 -e CLINLOOP_DEMO=1 ghcr.io/drnaushad/clinloopai:latest
# open http://localhost:8124/worklist
```

One click: [![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/drnaushad/clinloopai)
uses [`render.yaml`](render.yaml), which runs the same image with `CLINLOOP_DEMO=1` on a free Render
web service; the service's address is then a link anyone can open. The image honours `PORT`, so other
container hosts (Fly.io, Railway, Cloud Run) work the same way.

Never set `CLINLOOP_DEMO` on a server that holds real patient data.

### 5. Web cockpit (static demo)

```bash
python3 -m http.server 8123
# open http://localhost:8123/
```

The cockpit loads `data/cases.json` directly. Its local-LLM panel works only when the cockpit is
served from `localhost` with the API and Ollama running. On the public site it states that the
on-premise LLM is unavailable.

### 6. Imaging: PACS, imaging AI, outside reports, DICOM

See [`docs/IMAGING.md`](docs/IMAGING.md). In short:

- **PACS** (`CLINLOOP_PACS_DICOMWEB`): reads study labels only (modality, body part, date) over
  DICOMweb. "Was the follow-up adrenal CT done?" is then answered from the PACS itself.
- **Automatic image scanning** (`CLINLOOP_IMAGE_SCAN=1`, off by default): new PACS studies are sent
  to the approved imaging-AI products that apply to them. Each study is matched to exactly one
  patient, every image's patient ID is checked, and pixels are never stored. See
  [`docs/IMAGING.md`](docs/IMAGING.md) §4a.
- **Imaging AI as second reader** (`/api/v1/imaging/ai-results`, R047): a finding from an approved
  product that the report does not address asks a radiologist to look again. ClinLoop never
  diagnoses.
- **Outside reports** (`imaging.html`): PDF text or OCR (Tesseract, Korean and English). A person
  checks and corrects the text before filing.
- **DICOM analysis** (`imaging.html`): header safety checks (a wrong-patient image is refused), a
  study record, and imaging models. The built-in research chest-X-ray model is TorchXRayVision;
  approved vendor models can be added for any modality. Pixel data is never stored.
- **CT organ measurement** (`imaging.html`, `CLINLOOP_IMAGING_MODELS=totalseg`): a whole CT series
  is segmented by TotalSegmentator (research use). ClinLoop measures the aorta's short-axis
  diameter (abdominal ≥ 3.0 cm, thoracic ≥ 4.0 cm) and the spleen's length (> 13 cm). An abnormal
  measurement that the report does not mention asks a radiologist to look again (R047).
- **Vision-language model** (`vlm`): for example MedGemma on the hospital's own Ollama or
  OpenAI-compatible server. It gives a draft description, shown but never stored, and findings
  limited to a fixed list. Images are never sent outside the hospital network.
- **Approved vendor products**: see [`docs/VENDOR_IMAGING_AI.md`](docs/VENDOR_IMAGING_AI.md) and the
  placeholder template [`docs/imaging_models.example.json`](docs/imaging_models.example.json).
- **Clinical notes** (`patient.html` → *Read a clinical note*, or FHIR `DocumentReference`): plans
  written in notes ("repeat potassium in 1 week", "3개월 후 흉부 CT", "refer to cardiology") become
  tracked follow-ups (R048–R051), each with its source sentence. See
  [`docs/CLINICAL_NOTES.md`](docs/CLINICAL_NOTES.md); the wider graph-AI plan is in
  [`docs/GRAPH_AI_VISION.md`](docs/GRAPH_AI_VISION.md).
- **Report-reading accuracy**: a blind evaluation by three independent case writers covering 450
  synthetic reports (CT, MRI, X-ray, ultrasound, mammography, pathology; about a third Korean) and 60
  patient follow-up timelines. Scored once on untouched sets:
  - clean impressions: 97% correct;
  - full real-style reports: 80% on the first set, 87.5% after fixes on a new set;
  - follow-up status on timelines: about 85% correct; no follow-up wrongly shown as done once the
    defects found were fixed.

  Method, every defect found and the limits are in
  [`docs/ACCURACY_EVALUATION.md`](docs/ACCURACY_EVALUATION.md).
- **Whole-record test on EHR-style data**: a complete Synthea FHIR bulk export (120 patients, 144,758
  records) and the HL7 FHIR R4 examples ran without errors. An independent blind reviewer listed 210
  obligations:
  - **First pass:** the app found 87 and raised 1,048 loops, mostly noise from prescription renewals,
    known heart failure and dialysis creatinine.
  - **After the fixes:** it finds 149 (71%), 123 with the same status, and raises 194 loops; no follow-up
    is shown as done when it was not.

  Details and remaining disagreements are in [`docs/HOSPITAL_DATA_TEST.md`](docs/HOSPITAL_DATA_TEST.md).
- **Real hospital records (MIMIC-IV demo, 100 patients, via OMOP)**:
  - **The first run** raised 35,630 abnormal-lab obligations. A blind clinical review found only 30% of
    sampled obligations warranted.
  - **After the fixes:** about 500 obligations, 47–56% warranted on the same sample, and 15 of 16
    statuses agreed with the reviewer.
  - **Readers** for OMOP, MIMIC-IV, MIMIC-IV-Note, MIMIC-CXR and ECGs (PTB-XL), plus the data-use rules,
    are in [`docs/PUBLIC_DATASETS.md`](docs/PUBLIC_DATASETS.md).
- **Model-based second reader** (off by default): the hospital's own on-premise model reads each
  recent report.
  - **Clinical edition** (`CLINLOOP_SECOND_READER=silent`, or `=1`, which is held at silent): anything
    it quotes word for word that no rule tracked goes only to the quality team's log, never to care. The
    team judges each suggestion to measure what the reader would add
    ([`docs/SECOND_READER.md`](docs/SECOND_READER.md)).
  - **Research profile** (`=1`): such items open R058 for a clinician to review.
  - **Coverage:** with a small stand-in model, 16 of the rules' 17 first-pass misses would have
    reached a person.
  - **Workload:** 8% of normal reports were flagged.

  See [`docs/SECOND_READER.md`](docs/SECOND_READER.md).
- **Patient knowledge graph** (`patient.html`, `GET /api/v1/patients/{id}/graph`): every event the
  engine read (diagnoses, lab values, orders, medications, appointments, imaging studies,
  radiology reports, AI findings) on one time axis. Each obligation is drawn as a hyperedge from
  the event that created it to the follow-up that fulfilled it, or to the missing follow-up at
  its deadline, with its evidence chain and worklist state.

### 7. Governance: specialist sign-off and the critical-finding list

No rule should be used for patient care until a named specialist has reviewed it. ClinLoop records
that review; it cannot replace it.

- **Rule sign-off** (`governance.html`, `/api/v1/governance/rules`): a clinician approves, rejects or
  requests changes to a rule. Each sign-off is bound to the rule's **fingerprint** (a hash of its
  definition, plus the radiology decision code for radiology rules). If the rule changes, the
  sign-off becomes "needs re-review". `CLINLOOP_SIGNOFF_APPROVALS` sets how many distinct reviewers
  are required (default 1).
- **Critical-finding list**: ships as an example in `src/clinloop_engine/config/critical_findings.json`
  (ACR communication categories, a window per finding). A hospital copies it and points
  `CLINLOOP_CRITICAL_FINDINGS` at its own version. A clinical leader then approves it on
  `governance.html`. The approval is bound to the file's content hash.
- **Shadow mode** (`CLINLOOP_ENFORCE_SIGNOFF=1`; on by default with `install.sh` and `docker compose`,
  off in a bare `docker run` unless you pass it, and off in the public demo): loops from unsigned
  rules are still detected and stored. They are kept off the worklist and never escalate. R035
  also needs the approved critical-finding list.
- Every review and approval goes into the hash-chained audit log.

### 8. Validation studies

Both tools also read a folder of NDJSON or Bundle files (`--fhir fhir/`, e.g. `mimic_ingest` output). For
date-shifted research copies such as MIMIC, `chart_review sample --per-patient-end` judges each record at
its own last date. The plan for a first real-data study on MIMIC is
[`docs/STUDY_PROTOCOL_STAGE1A.md`](docs/STUDY_PROTOCOL_STAGE1A.md); MIMIC data must stay on the approved
machine and never be sent to an online AI service.

**Report reading** (does ClinLoop create the right obligations from each report?):

```bash
# Blind labelling sheet from a FHIR export: de-identified text, patient context, empty expected_rules
python -m src.validation.report_validation template --fhir export_bundle.json --out sheet.csv
# A radiologist fills expected_rules (e.g. "R003;R035"), then:
python -m src.validation.report_validation score --sheet sheet.csv --out result.json
```

This reports per-rule sensitivity and PPV with Wilson 95% intervals, and lists every disagreement
for adjudication. `data/radiology_validation_synthetic.csv` exercises the tool. Its labels were
written by the developers, so its agreement says nothing about real-world accuracy.

**Chart review** (was each follow-up really completed in time?):

```bash
# Draw a stratified sample of loops from a FHIR export; reviewers get a blinded packet
python -m src.validation.chart_review sample --fhir export_bundle.json --out review/ --per-stratum 20

# Two clinicians fill reviewer_1 / reviewer_2 (yes / no / unclear: "follow-up completed in time?"),
# an adjudicator resolves disagreements, then:
python -m src.validation.chart_review analyze --packet review/review_packet.csv --key review/prediction_key.csv
```

The analysis reports weighted sensitivity, specificity, PPV and NPV with stratified-bootstrap 95% CIs,
per-rule results, and Cohen's kappa between reviewers. This is the study that turns ClinLoop's
accuracy from a claim into a measurement.

**The full study** (retrospective accuracy → silent shadow run → stepped-wedge trial, with go/no-go
criteria, endpoints, sample sizes and ethics) is drafted for a partner hospital in
[`docs/STUDY_PROTOCOL.md`](docs/STUDY_PROTOCOL.md).

---

## Research benchmark: genuine ML and neural comparators (local draft)

`python src/run_benchmark.py` now compares the deterministic engine, a fitted logistic regression,
gradient-boosted trees and a fitted neural network with hidden layers `(32, 16)` on the **same** synthetic group holdout.
The old EMR/LLM simulators remain compatibility illustrations in `baselines.py`; they are excluded
from measured results and plots because they use reference labels to fabricate predictions.

The generated cohort has 300 synthetic event trajectories. Seed 42 selects connected groups, joining
all visits of one patient and exact duplicate predictor representations; the current run uses
207 training / 93 test trajectories. These are synthetic group counts, not hospital patient validation.
Preprocessing is fitted on the training partition only. No test-label-driven seed search or threshold
tuning occurs. The fixed research decision threshold is 0.5.

Predictors contain observed event types, a small clinical-condition vocabulary, status/flag counts,
relative timing and adjacent typed temporal edges. They exclude IDs, reference labels, outcome
annotations, scenario narratives, detector outputs and future events. These comparators do **not**
read raw report text, PDFs or images and are **not** graph neural networks or LLMs.

All four methods reached perfect classification in the 2026-10-26 synthetic rerun. That is evidence
that the generated task is easy and shares assumptions with the rule engine, **not** evidence of
clinical accuracy, improved patient outcomes or superiority over another medical system. It does not
resolve the separate report-extraction misses recorded in `docs/ACCURACY_EVALUATION.md`.

The target is an open **or delayed** synthetic obligation, including a task already completed late;
it is not a prediction that a patient currently needs treatment. Scores are uncalibrated research
outputs. Models stay in memory: no learned weights are served, no clinical tasks are changed, and
nothing is trained on real patient records. Outputs record split counts, overlap checks, runtime
versions, seed, convergence status and the rule-set version. No raw trajectories or patient keys
are copied into the aggregate evaluation output.

Use these tools to develop an honest comparison protocol. Before considering clinical ML: obtain
approved local data, independent clinician outcome labels and a task-specific evaluation; separate
patients, institutions and time periods as appropriate; lock model/prompt/checkpoint versions;
assess missed critical cases, false alerts, calibration, subgroup results and abstention; then run a
clinician-led silent pilot. An LLM's self-reported confidence is not calibrated clinical certainty.

Existing local MedGemma/EXAONE adapters provide deep neural text connections; image workflows additionally require a checkpoint that declares vision support and separate validation.
Fine-tuning, image models, graph neural networks and learned clinical prioritisation remain distinct
research projects with their own data and validation requirements. Keep model suggestions separate
from the graph's verified evidence of a performed follow-up.

Sources: [scikit-learn leakage guidance](https://scikit-learn.org/stable/common_pitfalls.html),
[group separation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupShuffleSplit.html),
[MedGemma intended use](https://deepmind.google/models/gemma/medgemma/),
[TRIPOD-LLM reporting guidance](https://www.nature.com/articles/s41591-024-03425-5).


---

## Implementation status

| Component | Status |
| --- | --- |
| Obligation rules, hypergraph, safety clock, risk scorer, loop detector | **Implemented** (deterministic, tested). Rules await specialist sign-off |
| Radiology report reading | **Implemented**: Fleischner 2017, Lung-RADS, BI-RADS, TI-RADS, ACR incidental findings, critical findings, body-region matching, English and Korean. Tested on synthetic reports only |
| Governance | **Implemented**: hash-bound specialist sign-off, critical-finding list approval, shadow mode. The sign-offs themselves must come from the hospital's specialists |
| FHIR R4 ingestion | **Implemented** for 8 resource types; LOINC lists and text patterns need checking against each hospital's coding |
| Loop registry, workflow, escalation, audit, open-loop rate | **Implemented** (SQLite) |
| Access log | **Implemented**: hash-chained record of every view of patient data (who, when, client address, which patients). Kept until the hospital deletes it; no automatic expiry |
| Report versions | **Implemented**: a final report replaces its preliminary version's loops; a finding dropped by the final report waits for a clinician |
| Rule-set version | **Implemented**: each loop and its `loop_opened` audit entry carry the version of the rules, guideline registry, critical-finding list and decision code that raised it |
| Pinned dependencies | **Implemented**: `requirements.lock` (Python 3.12), used by CI and the Docker image |
| API authentication | **Implemented**: hospital single sign-on (OpenID Connect with PKCE; roles from the identity provider's groups) and bearer tokens with roles for service accounts. Tested against a stub provider in a browser; not yet against a hospital's identity provider |
| Silent-run pilot (protocol Stage 2) | **Implemented**: `CLINLOOP_SILENT_RUN=1` keeps everything away from clinical care; weekly reproducible samples of overdue loops; blinded dual review of the protocol's three questions; an urgent open loop cannot be filed without a safety referral; PPV, true open loops per 1,000 patients per month beyond usual care, alert burden, delay, feed uptime and agreement against the go / no-go criteria; de-identified export. See [`docs/PILOT_RUNBOOK.md`](docs/PILOT_RUNBOOK.md) |
| Explainability and outcome tracking (Phase 6) | **Implemented**: every loop states its basis in plain words (finding with value or quoted sentence, rule, expected follow-up and deadline, how the deadline was worked out, what the record holds, guideline), shown first in the worklist and on EHR cards; technical detail folded away. Every loop is followed to its end from the audit log: acted on, time to first action and to closure, closed late, dismissed with reasons, and overdue loops nobody acted on (Quality page, `GET /api/v1/quality/outcomes`). Evidence ladder in `docs/regulatory/CLINICAL_EVALUATION_PLAN.md` |
| Korean hospital readiness (Phase 7) | **Implemented**: every loop's basis also in Korean (`basis_ko`), shown when the worklist is in Korean; 42 synthetic Korean and mixed-language reports in `data/radiology_validation_synthetic_ko.csv` (developer-labelled; tests the reader, does not measure accuracy); an aneurysm with no recorded sex now uses the lower repair threshold. Clinician review in `docs/CLINICAL_REVIEW.md` §3b |
| Practice mode on the public demo | **Implemented**: the website at clinloopai.app lets anyone try the whole clinical workflow on synthetic patients (worklist actions, patient-message approval, opt-out, rule sign-off, second-reader verdicts) with the server's rules, kept only in their browser until reset. Nothing is sent anywhere |
| Clinical edition by default | **Implemented**: `CLINLOOP_PROFILE` defaults to `core` (research features locked off; R022/R035 as the next-day documentation audit); research must be chosen on purpose. All seven pages checked on phone (360/390 px), tablet, laptop and wide screens in light and dark: no sideways scrolling, no text under 11 px, touch targets ≥ 24 px, one navigation and one sign-in line on every page, theme choice kept across pages. The public demo no longer shows integrations as "connected" |
| Language model in the clinical edition, silent (step 1) | **Implemented**: the on-premise second reader may run in the clinical edition in silent mode only. Suggestions go to the quality team's log (Quality page), never to the record, worklist or loops. Clinicians judge each one (real miss / already handled / not needed / wrong quote); an urgent real miss needs a safety referral. Precision per category with its 95% interval feeds the gate for ever showing suggestions to clinicians (`docs/regulatory/CLINICAL_EVALUATION_PLAN.md` §4). Hazard H-19, SR-24. Needs clinician review |
| Report reading, blind round 8 | **Measured and improved**: 240 new blind reports. First pass: 87.5% (Korean), 82.5% (hard English). After the fixes, a confirmation set written afterwards scored **91.2%** clinically equivalent (Korean 87.5%, English 95.0%), specificity 93.1%. Fixed: 6 missed-follow-up patterns, 1 missed critical-finding wording, 1 pre-existing missed anastomotic leak, and 10 false-alarm patterns. All 690 cases are regression tests. Synthetic reports: software verification, not clinical validation (`docs/ACCURACY_EVALUATION.md`) |
| Data pipeline hardening (Phase 5) | **Implemented**: one loop per lab result when a preliminary and a final version arrive; a follow-up with exactly the trigger's time stays uncounted and is labelled for the reviewer; access log exported as FHIR AuditEvent; a folder runner for Synthea / NDJSON (`python -m src.clinloop_engine.fhir_folder <folder>`). Synthetic runs test the pipeline, not clinical accuracy |
| Regulatory file (Phase 4) | **Drafted, not reviewed**: intended use, device-status assessment (MFDS, FDA non-device CDS criteria as a design test), risk management with traceability to code and tests, software lifecycle, SBOM, cybersecurity, clinical evaluation plan, post-market surveillance, instructions for use ([`docs/regulatory/`](docs/regulatory/README.md)). The `core` profile enforces the intended use in code. Needs a regulatory specialist, clinical lead and security officer to sign |
| Rule monitoring | **Implemented**: hourly check of each rule's alert volume and dismissals. Mostly dismissed alerts pause a non-critical rule (new alerts held back; work in progress stays visible); a volume jump alone only flags it; critical rules are only ever flagged. Resumed by an administrator with a note |
| Clinician worklist | **Implemented** (`worklist.html`): Korean/English, assignment, my loops, outreach approval |
| FHIR server sync | **Implemented**: SMART Backend Services login (RS384/ES384 signed key, or client secret for sandboxes), token renewal, connection check. Tested against a standards-following stub server; not yet against a vendor sandbox. Bulk FHIR export (`CLINLOOP_FHIR_MODE=bulk`) for Epic and similar, tested against a stub following the Bulk Data specification |
| Data-feed monitoring | **Implemented**: OK / STALE / FAILING / NEVER, audited alarm |
| Patient outreach | **Implemented** with clinician approval. Real delivery requires the hospital's KakaoTalk/SMS integration behind the webhook |
| Stage 1 validation toolkits | **Implemented** (report-level and chart review); await IRB approval and real, de-identified data |
| Synthetic data generator, benchmark, figures | **Implemented** (seeded) |
| BioMCP | **Connected** over MCP (stdio or streamable HTTP) to the open-source BioMCP server: 36 tools, read-only allowlist |
| Built-in guideline library | Static, curated guideline citations in code (`biomcp_server.py`, `/api/v1/guidelines/call`) |
| PACS | **Implemented**: study labels over DICOMweb QIDO-RS, with body-region matching. Tested against a stand-in DICOMweb server; not yet against a hospital PACS |
| Imaging AI | **Implemented** as a second reader (R047): approved products' results (FHIR or DICOM SR), plus an on-premise runner. Built-in model: TorchXRayVision (chest X-ray, **research use only**); vendor models over HTTP for any modality. Research findings open no loops by default |
| Outside reports | **Implemented**: PDF text and OCR (Tesseract kor+eng) with a human check before filing |
| DICOM analysis | **Implemented**: header safety checks (wrong patient refused), study record, model plug-ins, preview |
| CT organ measurement | **Implemented, research use**: TotalSegmentator on a whole CT series; aortic diameter, spleen length and organ volumes. Run live here on a public sample CT and a synthetic aneurysm phantom; not validated on hospital CTs |
| Vision-language model | **Adapter implemented**, for MedGemma or similar on an on-premise Ollama/OpenAI-compatible server. Tested against a stand-in server only: the model weights could not be downloaded in the build environment |
| Patient knowledge graph | **Implemented** (`patient.html`): API and bilingual SVG view of events and obligations |
| Follow-up breakdowns | **Implemented** (`quality.html`): bottlenecks by rule and missing step, equity gaps, workload by owner |
| Guideline versions | **Implemented**: registry of current editions. Rules citing an older one are flagged for re-review (today: R013, R025, R054) |
| Diagnostic patterns | **Implemented**: R052–R055 as graph motifs over each patient's events, with evidence links on the patient graph. Synthetic tests only; positive predictive value not yet measured |
| Clinical notes | **Implemented, rule-based**: FHIR `DocumentReference` notes and pasted notes (`patient.html`); plans → R048–R051 with the source sentence. Optional on-premise LLM suggestions, shown for review only. Tested on synthetic notes; extraction accuracy on real notes not yet measured — see [`docs/CLINICAL_NOTES.md`](docs/CLINICAL_NOTES.md) |
| EHR connector (MCP demo) | **Mock**: responses are labelled `simulated` |
| PubMed / Europe PMC | **Live** through the ClinLoop server: per-rule literature search and health checks. Only rule-level search terms are sent; never patient data |
| Connection status | The cockpit's badges, the "Live connections" count and the Connections panel show only what the server has verified. BioMCP counts as connected only when a small test search returns an article (running without internet shows "literature sources unreachable"). On the public site, with no server, the count reads "Demo · no server" |
| OMOP CDM, EHR writeback, cloud LLMs | **Not connected** (OMOP: no database; EHR: read-only by design; cloud LLMs: not used) |
| Counterfactual engine | **Fixed lookup table** of hand-written, illustrative trajectories for specific case IDs; no Markov simulation runs. The API and cockpit label them as not clinically validated |
| Compute status | **Measured**: the cockpit's Compute badge shows the server's real hardware (GPU name, or CPU only) and where each part runs. Hidden on the public site, which has no server. The earlier GPU demo (an untrained network) was removed |
| Safety-clock watchdog | **Implemented**: runs the detection engine over the demo cases and escalates deadline violations |
| Patient outreach agent | Drafts messages with the local LLM (Ollama, configurable address and model) from diagnosis-free facts. It strips model reasoning, blocks some definitive clinical claims (a short English and Korean
phrase list, not a complete filter: a clinician approves every message), and falls back to a fixed safe message |
| PHI de-identifier | Pseudonymises structured fields and scrubs embedded names, MRNs, resident numbers, phone numbers, dates and Korean addresses from free text. It **cannot** detect names of people absent from the structured record, so human review is still required before any external transmission |
| API health-economics / ethics-charter endpoints | Report the planned evaluation and the honest status of each safety pillar. No outcomes have been measured |
| API key test endpoint | Not implemented; reports `not_verified` |

---

## Roadmap

[`docs/LIFE_SAVING_ROADMAP.md`](docs/LIFE_SAVING_ROADMAP.md) sets out how ClinLoop moves from a
synthetic-data prototype to a system proven to save lives: clinical scope, scientific
contributions, validation studies and deployment.

## Data protection

- Commit only synthetic data. Never commit real patient records, exports, or credentials.
- `data/cases.json` contains synthetic demo patients only.
- Audit signatures use `CLINLOOP_SIGNING_KEY`; supply it from a managed secret store in any real
  deployment.
- Access records (`GET /api/v1/access-log`) are kept in the database until the hospital removes them.
  Korean rules on access records set minimum retention periods; back up the database accordingly.
  Behind a reverse proxy, set `FORWARDED_ALLOW_IPS` to the proxy's address so the record shows the
  user's address rather than the proxy's.
- See [`docs/PRODUCTION_READINESS.md`](docs/PRODUCTION_READINESS.md) for what is in place for a
  hospital pilot, the design decisions behind it, and what is still missing.

## Key references

- Callen JL et al. *Failure to follow-up test results for ambulatory patients.* J Gen Intern Med 2012 (PMID 22183961)
- WHO, *Global Patient Safety Report* 2024
- MacMahon H et al. *Fleischner Society guidelines for incidental pulmonary nodules*, Radiology 2017
- Perkins RB et al. *ASCCP Risk-Based Management Consensus Guidelines*, 2019/2020


### Integrated clinical/research completion candidate (2026-10-26, not published)

The candidate keeps the latest shared interface and combines the pending clinical safety corrections
with an offline comparison of rules, logistic regression, gradient-boosted trees and a small neural
network. See [production readiness](docs/PRODUCTION_READINESS.md) for the remaining human review gates.
No trained model is added to the clinical decision path or public selector.

For unstructured report text, run `node scripts/evaluate_report_review.cjs --check-fixtures` to
validate the 24 synthetic fixtures without inference. Once local GPU/model health is restored and
resource use is authorized, the existing evaluator can test an exact installed checkpoint:

```sh
node scripts/evaluate_report_review.cjs --model medgemma:27b --address http://127.0.0.1:11434 --output /tmp/clinloop-synthetic-text-evaluation.json
```

Choose a fresh private output path. Only fixed synthetic fixtures are sent; no patient file input or
cloud fallback is supported. A valid 64-hex checkpoint digest is required, and identity is checked
again after evaluation. These source/format and exact-fixture scores are not clinical accuracy.
See [report review](docs/REPORT_REVIEW.md) for error metrics and modality limits.

### Offline report study coordinator

For institution-approved deidentified research, the offline tool prepares separate blinded
reference worksheets and scores frozen outputs across the six supported text categories.
It performs no inference or network calls; real-patient approval and diagnostic accuracy are
not established. Start with the synthetic example and follow the
[study instructions](docs/REPORT_REVIEW.md#offline-report-study-coordination).

### Public interface consistency (30 October 2026)

The thirteen main workspaces and two synthetic connection screens share the same
navigation, bilingual page titles, English/Korean controls, Light/Dark controls, research notice and release
identity. Page links carry only allowlisted display language/theme values. Isolated
review, personal and sandbox pages keep these choices in memory or in page links;
they do not read shared sign-in credentials or save display preferences. The SMART
OAuth handshake remains separate from this presentation layer.

`version.json` is the source for the generated shell and cache keys. After changing
navigation labels or the release version, run `python scripts/build_workspace_shell.py`,
then `python scripts/build_workspace_shell.py --check`. Every public entry point uses
the same release key for local CSS/JavaScript, preventing old controls from mixing with
new page markup. The check also covers the two nested sandbox screens. Clinical source
text, model outputs, historical evidence dates and measurements retain their meaning.
