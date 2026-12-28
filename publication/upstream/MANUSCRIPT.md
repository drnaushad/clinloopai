# When two incomplete sources agree

**ClinLoopAI • fictional upstream-omission study • internal manuscript addendum**

## Question
Can the receiver detect a withdrawn supporting record when both the export and its manifest omit the withdrawal? The prior transport experiment assumed an intact sender. This study moves the failure before inventory generation and tests the consequences of changing where a second observation is made.

## Methods
We reused the 144 paired challenges under six observation conditions specified before implementation. All 864 transfers are dependent variants. The primary inventory is generated from the received rows. A separately pinned journal describes the same synthetic site, patient, action, episode, targets, cutoff and epoch. We compare all distinct records for each logical key. The scoped policy withholds the union of mismatched keys before revision selection. Missing, stale, structurally invalid or visibly shared-source attestations trigger a hold. A matching inventory never certifies a complete clinical record. A conventional existence join and SQLite check supported targets on the retained records. A separate JavaScript implementation enumerates versioned triples.

## Results

| Journal condition | Flagged packets / 144 | Spurious paths | Valid paths retained / 204 | Valid targets withheld / 174 |
|---|---:|---:|---:|---:|
| Exporter alone | 0 | 72 | 180 | 12 |
| Complete journal | 108 | 0 | 168 | 18 |
| Missing journal | 144 | 0 | 0 | 174 |
| Stale epoch | 144 | 0 | 0 | 174 |
| Same declared origin | 144 | 0 | 0 | 174 |
| Hidden shared omission | 0 | 72 | 180 | 12 |
| Journal also loses first action | 140 | 0 | 144 | 30 |

With a complete journal, holding every discrepant packet retained 60 valid paths. Selective reconciliation retained 108 more at the same flag count. Compared with accepting the exporter's view it also lost 12 otherwise valid paths. A blanket hold can score zero false credits by producing no evidence. Retention and ascertainment must therefore be reported alongside errors. In the shared-omission condition 36 spurious paths were concealed by alternative valid support for the same target.

## An identification limit
Consider two worlds. In one, review version 1 is current. In another, version 2 withdraws it, but the withdrawal never reaches either observable system. The packet, inventories and visible metadata are identical. Any method using only those inputs must produce the same output distribution in both worlds. It cannot both accept every valid original and reject every hidden withdrawal. An independent observation before the loss, or an explicit decision to defer, is required. This elementary observation is a falsification criterion for claims of complete detection.

## Interpretation
The measurable change follows from access to information and key-scoped reconciliation. It cannot be attributed to a uniquely superior graph or language model. The trusted pins and declared source roles are simulated. Freshness, authenticated origin, actual independence, alias resolution, partial pagination, cross-key invalidation and operational availability require separate assurance. The experiment uses the prior constructed failures, without independent event authors, human outcomes, language testing or representative failure frequencies. It measures no patient benefit. No statistical population inference is intended.

The prior language experiment is separate. Across 24 paired scenarios and 34 labels, expanded deterministic verification recovered 33 mentions versus 32 with the two-model gate. Of 144 requests, 20 failed generation or structure checks. Additional review affected 42 of 48 reports and only two of 22 raw edges qualified. These limitations and template overlap preclude an end-to-end accuracy claim.

## Decision
Hold clinical submission. Independent clinicians must test whether informed path selection reduces endorsement of withdrawn evidence without unacceptable loss of valid evidence. Results should include neutral or harmful effects. See the separate study plan. AI-assisted design, code, analysis and writing require human verification, authorship decisions, funding and competing-interest declarations, rights review and external oversight.
