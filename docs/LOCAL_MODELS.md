# Local models: roles, registry and measured capacity

ClinLoop uses three on-premise models through Ollama. Each has one role, and none decides follow-up:
the rules do. `GET /api/v1/models/registry` reports, for each role:
- the configured model and whether exactly that model is installed (digest, size, quantisation);
- the capabilities Ollama declares;
- its allowed use;
- its fallback, which is none: a missing model is reported unavailable and its feature does not run.

| Role | Setting | Default | Allowed use |
|---|---|---|---|
| text | `CLINLOOP_LLM_MODEL` | `exaone3.5:7.8b` | Drafts of Korean/English patient messages from the loop's facts; a clinician approves each |
| second_reader | `CLINLOOP_SECOND_READER_MODEL` | `medgemma:27b` | Re-reads reports; exact-quote flags go to a person ([SECOND_READER.md](SECOND_READER.md)) |
| vision | `CLINLOOP_VLM_MODEL` | `medgemma:4b` | Research only; locked off in the core profile |

**No silent substitution.** Before October 2026 the second reader fell back to "the best installed
model" when MedGemma 27B was missing. It now does not run at all, because a reader evaluated as
MedGemma must not quietly become another model.

## Measured on the development server (October 2026)

Single NVIDIA RTX A4500 (20 GB), Ollama 0.33.3, Q4_K_M models, short prompt, 80 output tokens:

| Model | Cold start (load) | Warm reply | Generation | GPU memory |
|---|---|---|---|---|
| exaone3.5:7.8b | 3.5 s (2.9 s) | 0.5 s | 103 tok/s | 5.2 GB |
| medgemma:4b | 3.7 s (3.4 s) | 0.3 s | 141 tok/s | 2.9 GB |
| medgemma:27b | 12.7 s (11.2 s) | 1.4 s | 30 tok/s | 17.5 GB |

- **One model at a time.** MedGemma 27B takes 17.5 of the GPU's 20 GB, so it cannot stay loaded beside
  the other two. Switching costs about 11 s.
- **Requests queue.** Four simultaneous 27B requests finished at 1.4, 2.9, 4.3 and 5.7 s. A real report
  takes about 3 s, so one GPU reads at most about 20 reports a minute, shared with every other user of
  that GPU.
- **Public use needs admission control.** Any public demo needs its own bounded queue and per-visitor
  quota, so it can never starve the hospital's own work.

## Korean interface preference for synthetic research

Report Review and Personal Workspace list eligible models from the browser device's connected Ollama. Report comparison lists installed models approved for the fixed synthetic catalogue by the demo gateway. The Korean interface preselects the exact tag `exaone4.5:33b`. If absent, choose another listed model explicitly. English keeps the first available option. Manual choices are separate for each language and last until disconnect or reload. Changing language does not call a model. A busy selector waits for the current request to finish.

This preference does not configure clinical roles, rewrite saved MedGemma results, change external providers or indicate clinical validation. The gateway and static site must both include the updated catalogue for new live demo options. Run `node tests/local_model_choice_browser.cjs` with Playwright and Chromium available to exercise all three pages with intercepted requests.
