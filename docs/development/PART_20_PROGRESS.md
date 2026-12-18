# Part 20 measured results

## Historical regression and new verifier

Part 19 reported 2/12 and 5/12 tiny fits, a failed 11/12 gate, and 0/160 raw exact for both the base and Part 18 adapter. The Part 19 tiny adapter scored 11 raw and 18 constrained exact against 136 for rules, with no exact complete selections. Its 133-parameter ranker tied the other ranked methods on 60 cases and tied linear on the independent 10/12 prose challenge. Previous artifacts and negative results are preserved.

The historical `measured_values` filtered each sentence independently and treated a rehearsal and a prohibited setting as literal current values. The recreated regression returned no measurement for the standby crate and two false conflict values for the lift. The new `measurements` function permits a bounded adjacent-sentence pronoun reference and filters event type, polarity, historical qualifiers and limits. The two cases now return 21 kg and no usable value respectively. This remains a narrow literal extractor, with no general coreference or temporal reasoning guarantee.

## Training and generalization

The local neural classifier fitted all 307 parameters from random initialization in 3,810 Adam minibatch updates. The combined linear and neural fit took 4.24 seconds; measured peak process working set was 357,793,792 bytes. All 307 numerical parameters changed. Development accuracy selected neural at 67.57% vs 67.35% linear. Numeric export and runtime probability parity passed. No new training dependencies were installed.

| Cohort | Neural accuracy | Linear accuracy | Deterministic accuracy | Neural false support |
| --- | ---: | ---: | ---: | ---: |
| SQuAD-derived held-out 840 | 69.17% | 63.45% | 52.38% | 139 |
| ACTOVYN-authored held-out 280 | 85.71% | 85.71% | 71.43% | 0 |

The external neural majority-insufficient baseline is close because the cohort has 574 insufficient labels. On the human-labeled gold-span and plausible-answer subset alone the neural model achieved 59.68%. The remaining external alternative candidates are provisional synthetic mismatches drawn from the same paragraph. The external false support count decreased from 236 linear to 139 neural at the cost of increasing incorrect refusals from 67 to 119. On the authored set both learned methods refused 40 of 80 positive claims. External contradiction generalization is untested. [Evaluation](../../ml/part20/evaluation.json) · [Selectivity and BM25 comparison](../../ml/part20/selectivity.json) · [Training manifest](../../ml/part20/manifest.json)

## Actual bounded read experiment

80 authored SQLite cases exercised a three-read budget with source scope, actual current excerpts, digest and citation verification, and read-only transactions. Thirty cases required an ownership hop; the second query uses the owner observed in the first read. The Part 19 comparator uses the existing narrow lexical experiment. The improved deterministic route uses the new ownership and measurement logic; AVE additionally gates candidate measurements with the learned classification. The ledger stayed unchanged. This comparison measures the effect of the verifier separately from the shared deterministic improvements, on repeated synthetic designs with explicit structured subjects and units.

| Route | Correct | Ownership-hop cases correct | False accepted answer | Incorrect refusal |
| --- | ---: | ---: | ---: | ---: |
| Part 19 | 40/80 | 10/30 | 0 | 30 |
| Improved deterministic | 80/80 | 30/30 | 0 | 0 |
| AVE gated | 70/80 | 30/30 | 0 | 10 |

The deterministic experimental reader has the strongest observed execution result. Neither experimental route is added to the production Action Agent. Hybrid routing and existing approvals remain active. [Execution evidence](../../ml/part20/closed-loop.json)

A separate 12-case authored free-form stress cohort without retuning produced 9/12 deterministic and 7/12 AVE-gated correct results. These include unfamiliar phrasing, excluded rehearsal measurements, conflicting readings, ownership paraphrases and multi-value passages. [Stress outputs](../../ml/part20/stress.json)

## Acceptance matrix

| Area | Result |
| --- | --- |
| Historical prose reproduction | PASSED |
| External acquisition and license | PARTIAL · SQuAD official files verified; HotpotQA host DNS failure |
| Training and numerical parity | PASSED · all 307 neural weights changed |
| External evaluation | PARTIAL · candidate verification only; no external contradiction labels |
| ACTOVYN-specific evaluation | PASSED on authored scope; useful supervision insufficient for broad deployment |
| Confidence and selectivity | PARTIAL · curves measured; no production threshold |
| Closed-loop actual execution | PASSED on narrow synthetic cohort |
| Learned superiority over deterministic execution | FAILED |
| Live diagnostic | PASSED |
| Optional Qwen0.6B preflight and adaptation | DEFERRED · insufficient measured resource headroom for justified CPU training |
| Production activation | DEFERRED |
| Independent review | DEFERRED · package and separate answer key available |
| Manual acceptance | DEFERRED · physical microphone, native picker, browser-toolbar zoom, Narrator, Office rendering, natural Hindi/Hinglish and independent AIR checks require actual observations |
| Regression | PASSED · 138 backend, 21 frontend, strict TypeScript and Vite build |

[Fresh landing capture](../screenshots/part20-landing.webp) · [AVE diagnostic capture](../screenshots/part20-model-lab.webp)

The existing loopback providers recovered after startup. On a fixed 60-case mixed subset, the pinned Qwen embedding baseline achieved 24/60 and AVE 42/60. On a nested 12-case subset, raw Qwen3 1.7B advisory verification achieved 5/12 and AVE 10/12. Embedding preparation and scoring took about 75.46 seconds, and advisory generation about 12.87 seconds. These small, stratified subset comparisons are distinct from the full held-out evaluation. [Local provider comparison](../../ml/part20/provider-probe.json)

The benchmark uses authored repeated templates and explicitly supplied measurement subjects; real open-ended multi-hop generalization remains unproven.

## Guided manual checks

1. Record a natural Hindi and Hinglish meeting with the physical microphone; review the transcript against what was spoken.
2. Select a real window in the native Windows screen picker, redact a region, stop capture, and confirm the camera or screen indicator disappears.
3. Use browser-toolbar zoom at 200% and Windows Narrator to inspect navigation, forms, focus and live feedback.
4. Open an exported Word, Excel and PowerPoint file in an already available native Office application, if installed. Record visible rendering, layout or missing software.
5. Share the separate 56-case blind package with reviewers and record actual independent labels. Existing AIR evaluation remains pending independent reviewers as well.

## Zero-Cost Compliance Report

Additional expenditure and mandatory additional runtime cost are both **₹0**. The only new downloads were the two free, CC BY-SA 4.0 official SQuAD 2.0 files (46,494,161 bytes total). No new dependency, model checkpoint, subscription, API, cloud training, additional hardware or billing was introduced. Existing local scikit-learn 1.7.2 and the Windows laptop performed training; production uses standard-library numerical prediction. [License, resource and acquisition evidence](../research/PART_20_RESEARCH.md) · [Dataset manifest](../../ml/part20/dataset-manifest.json)
