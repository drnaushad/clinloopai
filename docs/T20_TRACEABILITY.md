# T20 requirement / implementation / verification

| Requirement | Implementation / explicit limit | Tests / evidence |
|---|---|---|
| T20 model/parser/prompt/profile source binding | governance full package + exact configuration; release inventory; T11/T16 contract identities retained | test_t20_independent (source/config/restored timestamp), cycle1 (additional configuration), release_integrity tests; T11/T16 existing suite |
| T20 uncertain/incomplete/wrong-model/redirected VLM | imaging_ai strict response/model/stop/JSON/uncertainty, redirects false; XP04 still pending/off | independent VLM tests; existing test_vlm actual synthetic localhost protocol server |
| T20 saved source recheck and private errors | verified_saved_reading; public gateway; generic outreach guard logging | independent saved tests + cycle2; test_t20_security_recovery |
| Exact runtime, lock/SBOM, prompts/models, config and evidence | physical bounded inventory; trusted external pin; canonical expected structure; enabled model list empty | test_t20_release_integrity; independent cycle1+cycle2 |
| No invented approvals / exclusions remain pending | clinical require-eligible always denied; fixed XP01–11; existing matrix unchanged | release mode/config/tamper tests; source/hunk-bound human packet pending |
| Unauthorized network, malicious documents, injection | no active transport/model; inert T17 parsers; exact original context no execution | actual API source upload/context with blocked socket/requests; parser + T17/T19 adversarial suite |
| Leakage, exhaustion, failed audits, concurrency, expiry | existing T18/T19 gate, source and wire limits retained | test_t20_security_recovery; T18/T19/T19B unchanged independent tests |
| Restore/rollback/audit/config isolation | copied SQLite online backup + exclusive0600 destinations; immutable archive; active clinical cutover prohibited | T20 actual original evidence restore/expiry; existing T09/T17/T18/T19 rollback/tamper/restart tests |
| T01 October behavior reconciliation | T01_SAFEGUARD_DISPOSITIONS.json: 63 paths + behavior-level evidence; excluded paths never called retained | prior 63-path comparison + actual historical regression source; T03/T11/T16 + T20 tests |
| Dependencies / secrets / privacy / retention | unchanged pins/SBOM; sanitized signature scan; no credentials/real records; site retention and fresh advisory audit pending | dependency versions + wheel/image hashes; source artifact refusal; risk register |

Original frozen independent tests and historical assertions are preserved. The two existing VLM server fixture records gained required completion/model metadata; all old assertions are unchanged. New integration fixture corrections use distinct service/human grants and decoded Unicode/base64 fields; no access policy was relaxed. Git-missing fixtures execute in the exact host complement, never silently omitted from total acceptance. Detailed failing runs are retained. Passing tests are engineering evidence only.
