# Known limitations

For current scope, see [release acceptance](docs/final/ACCEPTANCE.md) and [manual checks](docs/final/MANUAL_ACCEPTANCE.md). The earlier part notes below are historical.

- Document Intelligence and Intelligent Memory are available. Other dedicated domain modules remain planned.
- Scanned PDF pages require OCR, which is unavailable. Text PDFs can lose layout order. Password-protected files are unsupported. XLSX reads stored values, so uncached formulas may appear blank. See [format and indexing limits](docs/architecture/KNOWLEDGE_ARCHITECTURE.md).
- Citation checks establish provenance and literal agreement with the source. Small-model passage selection can miss relevant text or cite true but irrelevant text. Use the evidence inspector to review important answers.
- The evidence viewer shows extracted text, page or row coordinates, and highlighted quotes. It does not render original PDFs or Office files in the browser. Older indexed PDFs receive counts when reindexed.
- VYN is an original rigid-joint interpretation of the supplied art. It has procedural facial and body motion. The reference does not supply rigged geometry or independently articulated fingers.
- Autonomous travel depends on safe space. Small viewports and busy layouts may show only docked gestures.
- WebGL 2 availability and browser graphics policy determine whether VYN uses the 3D renderer. The ordinary guide remains accessible with the explicit static fallback.
- The tested GPU runner timed out at warm-up. ACTOVYN requests CPU inference and caps generation at 400 tokens with a 2048-token context. Small models may give incomplete or incorrect answers; structured evidence checks can reject their output.
## Part 04

- Local folders are indexed from selected working-tree source. Git history and diffs are unavailable for local imports.
- Python and JS/TS/JSX/TSX support AST extraction for supported import forms. Graphs cover static relationships. TypeScript project path aliases and runtime dependency behavior are unresolved.
- Repository refresh publishes a new snapshot while reusing compatible parser results and vectors for unchanged files. Keyword entries and relationship resolution are rebuilt against the new inventory.
- Public history is limited to bounded recent summaries. Related issue lookup uses cached title terms. Rate limiting and offline access can prevent synchronization.
- Evidence requirements cover selected factual questions. Implicit requirements, natural-language false premises and multilingual sufficiency require more evaluation.
## Part 05

- Automatic language detection does not reliably handle Hindi-English switches inside a recording. Review ASR text before approving named owners, commitments or deadlines.
- Relative dates remain literal. Automatic diarization, broad media-codec support and a full enterprise audio corpus are outside current coverage.

## Part 05B

- Explicit Hindi padding improved one saved diagnostic to 58.3% WER. Proper names, technical phrases and mixed-language speech still need transcript correction. The artificial splice lost its Hindi portion and natural Hinglish was not tested.
- Audio-derived approvals require explicit review of the current transcript version. Corrections and successful retries require fresh transcript and task approval. Historical evidence and drafts remain inspectable. Earlier current audio approvals without a recorded transcript review require reapproval.

## Part 06A

- Action Agent handles the local issue-draft intent. Small-model interpretation and name-based source ranking can miss relevant records. Supply the exact file or symbol if there is no unique match in the selected snapshot.
- Interrupted runs preserve recorded writes for manual inspection. Approvals have to be given again in a fresh run.

## Part 06B

- Repository impact follows static imports in the selected snapshot. Runtime calls and unresolved dynamic imports remain outside verified coverage.
- The document brief selects a limited number of passages per source. Conflict detection handles simple labeled values. The project brief has the same coverage limit.
- The model route checks an instruction against explicitly selected context. A mismatched or ambiguous intent asks the user to clarify. Existing speech quality limitations still apply.
- Frozen routing scored 17/30 exact labels. Unsupported requests were particularly weak at the classifier level. The released server guards explicit publication and shell instructions before planning. Guided context discovery and an in-dashboard benchmark panel remain deferred. [Frozen evaluation](docs/feasibility/AGENT_EXECUTION_BENCHMARK.md)

## Part 07A

- ScreenCoach combines OCR with local evidence selection. It covers visible text, with limited explanation templates and no general visual interpretation.
- Only a selected screenshot or manual frame is analyzed. Chromium tab capture was verified. Native macOS, Linux, window and full-display capture were not independently exercised.
- PDF OCR handles up to three empty-text pages per attempt. It preserves digital text and records page warnings when applicable. Very slow or low-quality pages may require separate preparation.
- The capability endpoint matched this small held-out set. Raw Qwen classification remains weak, and the labels lack independent human review. Context candidates come from the chosen collection or validated snapshot and still require explicit selection.

## Part 07B

- The 108-case frozen holdout matched 96 exact labels. Document requests still over-defer in some phrasings, and some batch drafts are classified as single drafts. Intent and evidence labels need independent human review. Fully automatic context discovery remains unavailable.
- Native application-window and full-display selection, related zoom/DPR changes and native permission revocation require manual verification. The pixel sampler can miss small or transient changes. OCR guidance covers visible text and limited explanations. Low-contrast noise, generalized deskew, reliable tables and handwriting remain limited or unavailable.
- The PDF index processes a bounded subset of scanned pages. Expensive reindexing can produce partial results. Page coordinates and extraction metadata are stored when OCR produces them. Interactive PDF page overlay is still open.
- Hindi and natural Hinglish speech accuracy, automatic diarization, detailed GitHub commits and diffs, full pull-request review and issue analysis, and independent human evaluation remain open.

## Part 09

Native browser-toolbar zoom, Windows full-display and window-picker capture, manual screen-reader review, independently labelled intelligence fixtures and longer fresh speech recordings remain pending. PDF rendering supports the existing local Inter repertoire and rejects text requiring unsupported shaping. Office previews provide a structured approximation, and advanced templates and chart layouts remain limited. Template replay is available for registered workflow contracts. Git history requires a bounded SHA-1 bundle. Public detail depends on network availability, upstream data and unauthenticated quotas.

The evaluation retains a supported routing clarification, one unsupported request assigned a workflow by the raw classifier, and two low-contrast OCR mismatches. [Fresh evaluation](docs/feasibility/PART_09_EVALUATION.md)

## Part 10

Hybrid remains the default. Shadow training data and evaluation are small and provisionally labelled. Single-versus-batch meeting requests and publication negation remain failure modes. Native browser toolbar zoom, manual Windows capture picker, assistive technology, distinct presentation presets and Office visual rendering require additional verification. PDF complex-script shaping remains unsupported by the verified local font path.

The local correction download is unreviewed. Dataset promotion, model retraining and activation require explicit future work.

## Part 11

The AIR v2 corpus was provisionally labelled by its author. The registered v2 model ties v1 on aggregate accuracy on the new frozen split, while single-draft recall improved. Higher-scoring candidates on the frozen split were retained for future evaluation and did not override development selection. Actual assisted routing is pending. Raw Qwen can return schema-valid plans with wrong operations, wrong identifiers or unsupported claims. The app displays such advice separately from server-owned decisions.

LLM fine-tuning was blocked before provisioning. The Hindi speech fixture still had substantial transcription errors. Real-world OCR, natural Hinglish, native picker and manual accessibility checks remain pending.

## Part 12

- Assisted mode lost a scoped Hinglish summary completed by hybrid. Provisional scenario labels still require independent review.
- Browser layout smoke and CSS zoom evidence do not cover native screen sharing, native browser zoom or assistive technology. Native Office layout and a full control inventory also remain open.
- Part 12 changed the shared shell and core agent views. Full interaction refinement across the other modules remains open.

## Part 13

Part 13 repaired the recorded Hinglish assisted regression and separately resolved the Hindi request. Final independent labels, native Windows picker and physical microphone, Narrator, native browser zoom, native Office layout and exhaustive control acceptance are open. Natural code-switched speech reliability remains limited. See the [manual checks](docs/final/MANUAL_ACCEPTANCE.md).

## Demonstration playback

Fresh source checkouts show a setup message until media is provisioned. The supplied recordings use the public procedural VYN artwork, Windows English system narration and native 1440 × 810 capture. Rerunning capture requires a Windows machine with the verified local providers set up. The demonstration does not close the manual native acceptance or independent AIR review items.
