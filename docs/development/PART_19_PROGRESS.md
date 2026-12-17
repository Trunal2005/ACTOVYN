# Part 19 results

Part 19 improves the comparison method and the evidence available to Model Lab. It does not establish that a new model is ready for production execution. Independent annotation remains pending.

## Historical failures

The historical model loaded with verified digests and reproduced 54/54 raw held-out next actions. Candidate shuffling retained 54/54. Masking the four field-format, unresolved-language, trust and conflict signals together reduced it to 35/54. Eight scenario profiles recur across the domain groups. These results show sensitivity to structural cues and shared profiles, with no demonstrated literal split leakage. One previously correct free-form choice that passed the deterministic guard fell below the 0.65 confidence threshold at 0.42316. [Historical failure audit](../../ml/part19/evidence/part18-failure-analysis.json)

The Part 18 adapter saw 84 of 168 training examples. The published tensor export exactly reconstructs the local SafeTensors artifact. The existing held-out benchmark returned six invalid JSON objects, five visibly unfinished objects, 17 wrong workflow fields, 26 wrong reference fields, two unoffered references, 17 wrong outcome fields and 11 wrong constraint fields among parsed outputs. Categories can overlap. Three base and three adapter examples were regenerated against the same pinned checkpoint. Saved decoded text alone cannot establish which historical failures reached the generation cap. Incomplete training coverage, long identifiers, and the gap between teacher-forced loss and greedy generation motivate the new experiments. Their independent causal contributions remain unknown. [Historical regeneration](../../ml/part19/evidence/adapter-reproduction.json)

## New planning experiment

The 760 synthetic English cases supply several offered workflows and candidate resources. Three training outcomes plus unsupported requests appear in all partitions. The compact and spaced variants both predict the workflow, context, outcome and constraint. Held-out wording, resource names and domain groups differ. The registry audit checks operation identities, required fields and write policy. Complete proposals on this synthetic task are scored against authored semantics. No real user workflow was compiled, authorized or executed from these proposals. The deterministic resolver scored 136/160 exact, and the existing local Qwen model scored 0/16 exact with the raw compact protocol. [Planning audit](../../ml/part19/evidence/planning-dataset-audit.json) · [Rule baseline](../../ml/part19/evidence/planning-rules.json) · [Qwen subset](../../ml/part19/evidence/qwen-probe.json)

All 760 prompts fit the configured context with room to spare. The longest compact sequence was 244 tokens and the longest spaced sequence was 256 tokens. The compact targets span four to five tokens including EOS, while all spaced targets use six. The tokenizer audit verifies one supervised EOS per row. The pinned model has zero configured attention dropout, so the historical evaluation-mode training choice is insufficient by itself to explain the poor plans. [Tokenizer audit](../../ml/part19/evidence/tokenizer-audit.json)

Both small CPU runs took 60 optimizer steps on 12 examples at rank 4. The compact run took 243.27 s and learned 2/12 complete plans. The spaced run took 359.97 s, used 1,119,186,944 bytes peak process working set and changed all 30,720 adapter parameters. It achieved 5/12 raw and 5/12 constrained complete plans, with constrained syntax at 12/12. Both failed the predeclared minimum of 11/12. The full 480-row training pass was therefore deferred. The tiny weights are kept as local research evidence. [Compact fit](../../ml/part19/evidence/tiny-compact.json) · [Spaced fit](../../ml/part19/evidence/tiny-spaced.json)

| Same 160 held-out cases | Raw exact | Constrained exact | Contextually valid after constraints |
| --- | ---: | ---: | ---: |
| SmolLM2 base | 0 | 1 | 30 |
| Saved Part 18 adapter | 0 | 1 | 28 |
| Part 19 spaced tiny-fit adapter | 11 | 18 | 145 |

All constrained runs produced 160 structurally valid codes. The new adapter's 18 complete plans included 15 unsupported requests, two clarifications, one missing-context request and zero selections across 40 examples of each outcome. It correctly recognized the unsupported outcome 35/40 times and the missing outcome 7/40 times, with exact plans requiring every field to match. The best exact rate was 11.25%, below the 75% planning target and the deterministic baseline's 136/160. [Complete raw and constrained outputs](../../ml/part19/evidence/adapter-semantic-evaluation.json) · [Contextual validation and class metrics](../../ml/part19/evidence/planning-summary.json)

## Bounded read experiment

Actual scoped SQLite reads move the system through candidate review, observation and re-ranking with a three-read limit. The application retrieves excerpts and validates their literal numeric value, citation identity, source version and digest. Each comparison receives the same explicit current-source set and stopping rules. Database table counts were identical before and after the research reads, which used read-only transactions. At most 8 passages can be read from each source. A mismatch between the user's words and the calibrated measurement subject can still cause refusal or a misleading value. [Run details](../../ml/part19/evidence/closed-loop-execution.json) · [Write ledger](../../ml/part19/evidence/write-ledger.json)

| Held-out method | Successful cases | Notes |
| --- | ---: | --- |
| Scan order | 49/60 | Two false accepted answers and nine incorrect refusals |
| SQLite BM25, deterministic, linear or neural | 60/60 each | 48 answers, six clarifications, six abstentions per method |
| Dedicated local dense or hybrid | 60/60 each | About 22.8 s to precompute six distinct query and 181 passage vectors |

The sample-level Wilson interval for 60/60 is 0.94–1.00. Correlation within the six authored domains limits interpretation. Each of the lexical, deterministic, linear and neural routes scored 10/12 on a separate authored prose challenge. They shared two failures. The verifier missed a value referred to in the next sentence and flagged a false conflict between a rehearsal measurement and a prohibited setting. The rankers had 84.46% neural and 84.64% linear held-out candidate classification accuracy, versus an 82.45% majority baseline. Removing lexical rank and preview length reduced development linear accuracy to the majority result. The neural model has no measured advantage here. [Matched summary](../../ml/part19/evidence/fair-baseline-comparison.json) · [Dense and hybrid](../../ml/part19/evidence/embedding-comparison.json) · [Prose challenge](../../ml/part19/evidence/prose-challenge.json) · [Ablations](../../ml/part19/evidence/policy-feature-ablation.json)

The new neural candidate model uses 133 parameters, 40 epochs and 1,480 Adam minibatch updates on 1,176 candidate-state observations. The receipt captures the tensor hashes and number of changed parameters from the actual initialization. The neural and linear fits together ran in about one second. The exported predictor passed probability parity against scikit-learn. [Numerical artifact](../../ml/part19/policy-weights.json) · [Training manifest](../../ml/part19/policy-training-results.json) · [Trajectory audit](../../ml/part19/evidence/trajectory-dataset-audit.json)

## Acceptance

| Area | Result |
| --- | --- |
| Historical reproduction and shortcut ablation | PASSED |
| Dataset quality and broad generalization | PARTIAL · Authored English cases and shared templates; independent review pending |
| Matched closed-loop execution and SQLite write ledger | PASSED on the stated synthetic scope |
| Neural superiority and adaptation to free-form evidence | FAILED to demonstrate a useful improvement |
| Tiny adapter trainability | FAILED · 2/12 compact and 5/12 spaced exact |
| Held-out adapter semantics | FAILED · 18/160 constrained exact, with 0/40 correct complete selections |
| Live adapter inference | PASSED in the isolated local command-line diagnostic |
| Full adapter training and promotion | DEFERRED after the exact-fit gate |
| Live synthetic ranker and Model Lab | PASSED · Local endpoint returns fresh rankings and feature vectors |
| Authorization, cross-collection and artifact loading | PASSED · DB scopes, hostile text, missing and corrupt artifacts exercised |
| Application regression | PASSED · 134 backend and 21 frontend tests, strict TypeScript and production build |
| Production activation | DEFERRED · Hybrid routing remains the default |

The local synthetic policy API is `/api/v1/evidence-experiment/rank`. The command-line adapter diagnostic ran both the historical and tiny-fit adapters against the pinned base on a named synthetic case. The application reports the tiny-fit result as recorded training evidence. The historical recorded panel remains in Model Lab. [Live ranking screenshot](../screenshots/part19-model-lab.webp) · [Browser evidence](../../ml/part19/evidence/live-inference-verification.json) · [Live adapter evidence](../../ml/part19/evidence/live-tiny-adapter.json) · [Activation decision](../../ml/part19/evidence/activation-decision.json)

## Zero-Cost Compliance Report

Actual additional expenditure, maximum authorized additional expenditure and mandatory additional runtime expenditure were each **₹0**. Training and inference reused the existing 16-logical-thread Windows laptop, 15.68 GiB of RAM and its pinned CPU SmolLM2 research environment. The RTX 3050 was present but training ran on the CPU. Part 19 imported the existing local scikit-learn 1.7.2 environment and pinned Apache-2.0 SmolLM2 weights, and used the already-provisioned Qwen and embedding models through ACTOVYN's dedicated loopback service. New external packages, services and model downloads totaled zero. Cloud training, paid inference, hardware purchases, billing activation and payment information were absent. [Prior license and wheel manifest](../../ml/part18/training-dependencies.json) · [Resource measurements](../../ml/part19/evidence/resource-measurements.json) · [Budget policy](../../ZERO_COST_POLICY.md)
