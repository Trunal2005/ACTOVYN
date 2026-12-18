# Part 21 independent-style validation and stabilization

Part 21 added no models, agent tools, paid services or dashboards. It evaluated the published Part 20 product, reproduced negative research results, fixed grounding and documentation defects, and exercised actual local workflows. The owner confirmed physical acceptance and independent reviewers were unavailable.

## Model findings

The [model inventory](../final/MODEL_INVENTORY.md) identifies locally fitted, locally adapted and externally pretrained providers. No learned model promotion or threshold adjustment occurred. The frozen 80-case replay reproduced deterministic 80/80 and AVE 70/80 outcomes. All ten failed cases were adjacent-sentence measurement examples. The deterministic route extracted the expected value, and the actual AVE argmax selected `insufficient` for every case (approximately 0.7474 versus 0.2525 supported). Their feature vectors include perfect adjacent-window coverage but only one-third sentence-level question coverage. This identifies classification rejection as the immediate cause. It does not establish a unique causal feature explanation. Retrieval had already provided the required evidence. The read ledger remained unchanged. [Replay evidence](../final/evidence/part21/ave-replay.json)

Fresh frozen 63-case intent predictions were 57/63 for both AIR v1 and v2, with macro F1 .899 and .901 respectively. Each corrected four cases the other missed. The Wilson 95% interval is approximately 80.7–95.6% for each; grouped provisional examples limit interpretation. On the same selected 18-case subset, AIR raw classification yielded 17/18 and 16/18; the actual hybrid endpoint yielded 12/18 under the historical workflow/outcome-to-label projection. The operational router may combine clarification and out-of-scope outcomes; this score measures the projected label, with authorization assessed separately. [Intent replay](../final/evidence/part21/air-replay.json)

Part 18 ranking and adapter, Part 19 ranking and adapter, and Part 20 external, deterministic and Qwen advisory evaluations remain in their original model-specific contracts. Their failures are preserved and do not justify additional training. Independent labels remain absent, production hybrid routing is retained, and AVE remains research-only.

## Product validation and defect correction

Six formats of the licensed external SQuAD passage produced the expected cited answer. One scanned PDF incorrectly refused. The same deliberately unanswerable phone-number question was incorrectly answered twice using irrelevant historical evidence. Source inspection found the generic requirement and loose quote overlap susceptible to false support. The new explicit phone field requirement checks a directly bound phone number and excludes date-shaped or unrelated numbers. It rejected the real same-store counterexample, retained the positive country answer, and the browser repeated actual upload, citation inspection and abstention. The stale README installation anchor was also corrected. [Real-world testing](../final/REAL_WORLD_TESTING.md)

The browser completed imported audio transcription and correction, evidence extraction, exact approval and persisted local draft, safe repository import and architecture source highlighting, native screenshot OCR and referenced guidance, six actual export formats and fresh template replay. Native desktop Office re-opened and rendered short Word, Excel and PowerPoint exports. Source digests and inert spreadsheet strings were verified independently.

## Acceptance matrix

| Surface | Status | Evidence / remaining work |
| --- | --- | --- |
| AVE failure analysis | PASSED | All 10 reproduced; deterministic route remains stronger |
| Independent evaluation and usability | USER ACTION REQUIRED | 0 consenting independent reviewers or external usability participants; [package](../final/INDEPENDENT_EVALUATION.md) |
| Real-world documents | PARTIAL | Six correctly cited formats; scanned PDF refusal remains |
| Browser user workflows | PASSED for exercised file and synthetic cases | Actual persisted approval and file scope checked |
| Physical microphone and native screen picker | USER ACTION REQUIRED | Owner unavailable; uploaded-file workflows passed |
| Accessibility | PARTIAL | 30 viewport checks from 768/390/320 px across ten routes, keyboard search/focus and Escape, AVE input measured contrast 15.98:1 with solid focus outline, reduced-motion context; native toolbar zoom and Narrator pending |
| Office visual rendering | PARTIAL | Native eight-page/slide sample contact sheet passed visual inspection; complex chart/edit interactions pending |
| Security | PASSED for exercised boundaries | Host and origin rejection, isolation, duplicate effect checks; no complete security certification |
| Performance | PARTIAL | Launch, navigation, providers, indexing, bounded reads, idle and frame scheduling measurements; uninstrumented conditions recorded |
| Reproducibility | PASSED for existing workstation | Separate fresh Part 20 Git checkout at a path containing spaces, real setup, demo launch, repeat launch, readiness, shutdown, backup and restore. Final targeted code changes tested in canonical checkout. Clean-machine setup not claimed |
| Regression | PASSED | 138 backend tests, 21 frontend tests, strict TypeScript and production build |

[Performance](../final/PERFORMANCE_REPORT.md) · [Security review](../final/SECURITY_REVIEW.md) · [Manual steps](../final/MANUAL_ACCEPTANCE.md) · [Known limitations](../final/KNOWN_LIMITATIONS.md)

## Zero-Cost Compliance Report

Actual additional expenditure **₹0**. Mandatory additional runtime expenditure **₹0**. No new dependencies, pretrained weights, paid services, cloud processing, hardware, subscriptions, or billing. The separate checkout reproduced the existing pinned Python/npm locks using cached package resources. The public passage reused the previously downloaded CC BY-SA 4.0 SQuAD data. Local Office was already installed and reused. The existing browser, local Ollama, Whisper, OCR and CPU performed the checks.
