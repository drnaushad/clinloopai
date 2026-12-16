# ClinLoop AI — on-premise image: API, clinician worklist, cockpit, BioMCP
#
#   docker run -p 127.0.0.1:8124:8124 -v clinloop-data:/var/lib/clinloop \
#     -e CLINLOOP_API_TOKENS=... -e CLINLOOP_SIGNING_KEY=... ghcr.io/drnaushad/clinloopai
#   → http://localhost:8124/worklist.html
FROM python:3.12-slim

LABEL org.opencontainers.image.title="ClinLoop AI" \
      org.opencontainers.image.description="Closed-loop clinical safety monitoring: API, clinician worklist and cockpit" \
      org.opencontainers.image.source="https://github.com/drnaushad/clinloopai"

# All runtime state lives on the /var/lib/clinloop volume: the loop registry,
# the outreach outbox and BioMCP's cache (HOME / XDG_CACHE_HOME).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CLINLOOP_DB=/var/lib/clinloop/clinloop.db \
    CLINLOOP_OUTBOX=/var/lib/clinloop/outbox.jsonl \
    CLINLOOP_WEB_ROOT=/app/web \
    HOME=/var/lib/clinloop \
    XDG_CACHE_HOME=/var/lib/clinloop/cache

# OCR for outside reports (Korean and English)
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-kor \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt requirements-api.txt requirements.lock ./
# Exact, tested versions (requirements.lock); the requirement files give the allowed ranges
RUN pip install --no-cache-dir -r requirements-api.txt -c requirements.lock

# Optional on-premise imaging model (research use only): docker build --build-arg WITH_IMAGING_AI=1
# Installs PyTorch + TorchXRayVision and bakes the weights into the image, so no internet is needed.
ARG WITH_IMAGING_AI=0
# PyTorch build for the optional imaging models: CPU by default. For an NVIDIA GPU, build with
# --build-arg TORCH_INDEX=https://download.pytorch.org/whl/cu124 and run with --gpus all.
ARG TORCH_INDEX=https://download.pytorch.org/whl/cpu
ENV CLINLOOP_MODEL_DIR=/opt/clinloop/models
RUN if [ "$WITH_IMAGING_AI" = "1" ]; then \
      pip install --no-cache-dir torch --index-url "$TORCH_INDEX" \
      && pip install --no-cache-dir torchxrayvision \
      && python -c "import torchxrayvision as x; x.models.DenseNet(weights='densenet121-res224-all', cache_dir='/opt/clinloop/models')"; \
    fi

# Optional CT organ segmentation (research use only): docker build --build-arg WITH_CT_SEGMENTATION=1
# Installs PyTorch + TotalSegmentator and bakes the 3 mm "total_fast" weights into the image.
# Its usage statistics are switched off by ClinLoop before every run (config on the data volume).
ARG WITH_CT_SEGMENTATION=0
ENV TOTALSEG_WEIGHTS_PATH=/opt/clinloop/totalseg \
    TOTALSEG_HOME_DIR=/var/lib/clinloop/totalseg
RUN if [ "$WITH_CT_SEGMENTATION" = "1" ]; then \
      pip install --no-cache-dir torch --index-url "$TORCH_INDEX" \
      && pip install --no-cache-dir TotalSegmentator \
      && TOTALSEG_HOME_DIR=/tmp/totalseg totalseg_download_weights -t total_fast \
      && rm -rf /tmp/totalseg; \
    fi

COPY src ./src
COPY data/cases.json data/fhir_example_bundle.json data/radiology_test_bundle.json data/demo_reports.json ./data/

# Web UI, served by the API at / (only these files are exposed)
COPY index.html worklist.html governance.html imaging.html patient.html quality.html pilot.html analyse.html reports.html review.html validation.html deployment.html private.html version.json config.js manifest.json sw.js favicon.ico ./web/
COPY css ./web/css
COPY js ./web/js
COPY scripts/build_engine_manifest.py ./scripts/build_engine_manifest.py
RUN python scripts/build_engine_manifest.py --manifest web/js/engine_manifest.json --bundle-output web/js/engine_sources.json
COPY icons ./web/icons
COPY demo/examples ./web/demo/examples
COPY demo/api ./web/demo/api
COPY public-models.json ./web/
COPY data/validation_status.json data/deployment_modules.json data/research_release_status.json data/report_review_schema.json data/engineering_release_status.json ./web/data/
COPY data/cases.json data/fhir_example_bundle.json data/radiology_test_bundle.json ./web/data/
COPY smart ./web/smart
# Only the two public evidence documents linked from Validation; never copy all docs.
COPY docs/reviews/RETURNED_REVIEW_CORRECTIONS_20261027.md docs/reviews/gmlp-gap-assessment-20261027.json docs/reviews/EVIDENCE_REVIEW_20261029.md ./web/docs/reviews/
COPY docs/releases/20261030.md docs/releases/20261102.md ./web/docs/releases/

# Unprivileged user; state on a mounted volume
RUN useradd --system --uid 10001 --home-dir /var/lib/clinloop clinloop \
    && mkdir -p /var/lib/clinloop/cache \
    && chown -R clinloop /var/lib/clinloop
USER clinloop
VOLUME ["/var/lib/clinloop"]

EXPOSE 8124
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD python -c "import os, sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:%s/api/v1/health' % os.environ.get('PORT', '8124'), timeout=4).status == 200 else 1)"

# CLINLOOP_API_TOKENS and CLINLOOP_SIGNING_KEY must be supplied at runtime.
# PORT may be set by a hosting platform; CLINLOOP_DEMO=1 starts the public demo (synthetic data only).
CMD ["sh", "-c", "exec uvicorn src.clinloop_engine.api:app --host 0.0.0.0 --port ${PORT:-8124} --no-access-log"]
