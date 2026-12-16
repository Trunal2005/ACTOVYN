# Part 07B implementation and acceptance

**Overall status: PARTIAL.** The existing local product and approval model remain in use. Independent intent and evidence review, broad real-world OCR validation, and native window/display verification remain open.

| Scope | Status | Result |
| --- | --- | --- |
| Hybrid intent routing | PARTIAL | 96/108 exact labels (88.9%). The 95% target was missed. The router safely deferred all 12 unsupported cases. Three separate live embedding and Qwen probes recommended a read-only document workflow. |
| Screen evidence | PASSED for tested tab and screenshot flows | Browser-local frame sampling plus a 90-second server limit invalidates live evidence. Native Tesseract and Qwen backed the visible timeout example, and a question about an absent passcode abstained. |
| Screenshot privacy | PASSED for tested flows | The request contained redacted pixels, and the hidden marker did not reach OCR. Clear, bounded processing, cancellation and current-frame checks passed. |
| Native Windows window and full-display capture | NOT RUN | The browser chooser supports these surfaces where available. Native deny/revoke, cross-surface switching, browser zoom, and display scaling need interactive verification. |
| OCR robustness | PARTIAL | Compared profiles on 60 controlled variants and separate edge fixtures. Low-contrast noise remains unreliable. A representative licensed collection of real application screens and scans was unavailable. |
| PDF extraction | PARTIAL | Native tests preserved embedded text and classified scanned, duplicate, blank, unrecognized and budget-limited pages. The rotated fixture recovered after retry. Scoped page outcomes survived reopening SQLite and were removed on deletion. Very large production files and interrupted native OCR followed by full reindex still need testing on a broader corpus. |
| Claim verification | PARTIAL | All 20 authored guard fixtures matched after fixing a monetary distractor. Seven separate live document questions matched expected outcomes and citations. Positive live screen and PDF Qwen results were verified separately. Broader cross-module claim entailment and independent annotation remain open. |
| Write authorization | PASSED for isolated tests | 0 unauthorized writes, 1 authorized write and 0 duplicate writes after two concurrent confirmations and a replay. Broader negative cases exercised scoped IDs, request origin, stale preview hashes and upload limits. |

The previous router relied on a narrow set of English cues. Screen guidance could persist while the shared content had changed. The first PDF OCR attempt also accepted moderately confident upside-down text, and reimbursement validation matched any money in the same sentence. The changes address these causes at the route, capture, extraction and citation boundaries respectively.

### Changes by area

- Routing and execution live in `backend/app/{intent_routing,intent_suggestions,agent,agent_workflows}.py` and the Action Agent and Smart AI Engine views.
- Screen capture and diagnostics live in `backend/app/{screencoach,ocr}.py` and `frontend/src/features/screen/`. VYN consumes the screen activity events alongside existing backend workflow and knowledge activity.
- PDF outcomes and extractive evidence use `backend/app/knowledge/`, `backend/app/evidence_policy.py` and the Document Intelligence view. The version 9 migration adds scoped page reports.
- Benchmarks and fixtures are under `benchmarks/{agent,evidence,ocr}/`. Focused regressions are in `backend/tests/test_part_07b.py` and `frontend/tests/part_07a_browser.py`.

### Reproduction and next phase

Use the existing startup commands in the [README](../../README.md). Run the [manual capture checklist](PART_07B_CAPTURE_CHECKLIST.md) on Windows with disposable windows and no private material. The next phase should add independently reviewed, realistic requests and consented test material, then measure native capture and improve the documented OCR and routing misses on a new holdout.

Evidence lives under `test-output/part-07b/`, with raw case output, screenshots, logs, older incomplete attempts, and the source recovery archive. The checkout has no Git metadata.

Backend and frontend suites passed with 88 and 18 tests respectively. The production build passed with the existing renderer-size warning. The workspace, eight ScreenCoach and adjacent flows, and the six-workflow Chromium regression passed. VYN's autonomous-motion check timed out while other browser workloads were active and passed on an isolated rerun. All sixteen localhost URLs returned 200. The dedicated Ollama listener also answered on port 11435.

### Zero-Cost Compliance Report

Part 07B introduced zero dependencies, services, models, downloads, runtime assets, license changes or hardware requirements. Synthetic benchmark assets were authored locally. Tests used the already provisioned browser, Python virtual environment, native OCR and PDF stack, and cloud-disabled loopback Ollama without paid accounts or network inference. Measured OCR memory and latency are linked in the [OCR benchmark](../feasibility/OCR_BENCHMARK.md). Additional expenditure and mandatory additional runtime expenditure were both **₹0**. Existing versions and licenses are recorded in [Third-party notices](../../THIRD_PARTY_NOTICES.md).
