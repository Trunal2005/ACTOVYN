# Part 16 stabilization

## 16A · Canonical source checkpoint

The Git history and current source belong to the ACTOVYN publication checkout on this workstation. Public main and the checkout began Part 16 at bf0d9bde8374876b809804633c8b8d0c2682279a. The outer workstation directory has no Git metadata and was serving its own build on port 8000. The 150-file comparison found seven differences or absences, including the three private fallback images, renderer wording, local demo assets tooling and documentation. The private SQLite store, optional native tools and provisioned MP4s live in the outer directory. The two authored media masters and their replay evidence are archived in ignored Part 15 output.

The canonical checkout now serves production directly on port 8000. The ignored per-checkout paths file points to the existing workstation store, speech, OCR and public MP4s without copying them into the repository. Use ordinary reviewed commits and a fast-forward push from canonical Git history. Private character references stay in the outer directory. The canonical production build uses the repository's procedural fallback artwork.

## 16B · Startup implementation checkpoint

The Windows batch files delegate to the shared launcher and diagnostics. The existing workstation passed locked package reuse and the production build. The launcher refused to take over port 8000 until the original owner stopped. The original owner released port 8000 gracefully. Canonical production then started in 6.3 seconds and reused the same listener in 5.0 seconds in the initial timed run. The synthetic launcher seeded port 8013 once and reused the same collection on a second launch. The readiness command confirmed pinned Gemma and Qwen generation models, Qwen embeddings, both AIR registries, Whisper and Silero fingerprints, Tesseract language availability, SQLite FTS5, and both media fingerprints. A fresh checkout rejected startup before setup. [PowerShell CLI](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_pwsh) · [Python virtual environments](https://docs.python.org/3/library/venv.html) · [Ollama offline model inventory](https://docs.ollama.com/api/tags)

## 16C · Defects reproduced and repaired

| Control | Expected and observed | Cause and regression |
| --- | --- | --- |
| Demo player cut selector | Reselecting the active video should preserve the current chapter. The paused video stayed at the right time while the active chapter indicator disappeared. | Selection reset the time even when the video element stayed mounted. The cut handler now preserves time and the browser test reselects the active cut while paused. |
| Action Agent to Artifact Studio | A completed registered local draft should open as a source-linked artifact. The legacy projection rejected the registered workflow result with HTTP 422. | Registered writes return a saved draft list. Artifact Studio now projects the verified completed result and checks its collection and evidence. Tests cover a clean source, another collection, an unapproved run and instruction-like content. |
| Cross-checkout startup | A launcher could treat a service started from another ACTOVYN tree as its own running app. | Startup now checks the same PID, process creation and exact command receipt used for shutdown. The existing occupied port test verified the launcher left the other service in place. |

## 16D · Native and accessibility

Synthetic WAV import and actual local Whisper were exercised in Chrome. Physical microphone, native capture chooser, browser toolbar zoom, Windows Narrator, and Office visual layout require the actions in the manual acceptance sheet. Independent AIR annotation remains a separate requirement. Model predictions remain diagnostic and the default route remains hybrid. [Manual acceptance worksheet](../final/MANUAL_ACCEPTANCE.md) · [Browser capture permissions](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getDisplayMedia) · [Microphone permissions](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia) · [WCAG reflow guidance](https://www.w3.org/WAI/WCAG22/Understanding/reflow)

## 16E · Recovery checkpoint

Backup and restore into new directories passed for three synthetic originals. A restored production process on port 8017 returned the expected three synthetic documents through its collection endpoint. The ordinary personal service stayed separate throughout. [SQLite Online Backup API](https://www.sqlite.org/backup.html)

The production browser completed the dispatch workflow with external browser requests blocked. It indexed a new handover, inspected the citation, and visited an unsupported question. It imported and transcribed a synthetic WAV, reviewed the transcript, and extracted and approved a task. It inspected the stored repository and source relationship, confirmed the precise local draft, and independently read back the matching SQLite row. Artifact Studio exported the saved draft as PDF. The browser also replayed a read template after rebinding context, saved a memory note, ran redacted frame OCR and opened model diagnostics. The run, draft and artifact identifiers are recorded in the ignored local browser receipt. Seven additional uploads verified plain PDF, scanned PDF, DOCX, TXT, Markdown, CSV and XLSX indexing and a cross-collection rejection.

The existing MP4s passed final localhost playback, fullscreen, pause and resume, captions, chapter selection and public HTTP and SHA-256 checks. The browser verified 320 CSS-pixel reflow across six pages and keyboard focus in workspace search. These checks do not establish native toolbar zoom or full accessibility conformance.

## Acceptance matrix

| Surface | Status | Verified scope or remaining check |
| --- | --- | --- |
| Canonical source | PASSED | Port 8000 runs from the reviewed Git checkout with its configured personal data path. |
| Windows setup and startup | PASSED | Locked setup on the workstation, clean prerequisite failure, repeat launcher, real health, actual port conflict refusal. |
| Shutdown and demo isolation | PASSED | Verified owned stop and restart, independent Ollama port checked, separate synthetic store and one-time fixture setup. |
| Provider readiness and local inference | PASSED | Local Qwen generated a reply, models and Whisper/Silero hashes verified, OCR checked, and AIR v1/v2 predictions exercised. |
| Documents, memory, repository | PASSED | Scoped real indexing, citation inspection, seven format samples, persisted memory and static source relationships. Representative scenarios only. |
| Agent authorization and effects | PASSED | Exact approval, completed run, independent SQLite read-back and verified PDF attached to the approved result. |
| Speech and OCR | PARTIAL | Synthetic WAV and real local OCR passed. Physical microphone, natural Hindi/Hinglish recordings and native system sharing remain open. |
| Artifact exports and Teach Once | PASSED | Six formats were downloaded and reopened by their parsers. Scoped template replay passed. |
| VYN | PARTIAL | Actual reduced-motion guidance control worked. Full motion and interruption permutations were outside the final browser scenario. |
| Player | PASSED | Public digests and both production cuts, including captions, seeking and fullscreen. |
| Accessibility | PARTIAL | 320 CSS-pixel reflow and keyboard search passed. Native zoom and Narrator remain open. |
| Recovery | PASSED | Three synthetic originals survived backup, restore and production startup in a separate store. |
| Native manual acceptance | USER ACTION REQUIRED | Physical microphone, Windows chooser, native zoom, Narrator and Office visuals. |
| Independent AIR review | USER ACTION REQUIRED | Use the frozen reviewer worksheet. Assisted reads stay explicit and read-only. |

The existing academic files remain available. For a viva, begin at the synthetic app, inspect a citation, confirm one local draft, open the exported artifact, and show AIR diagnostics as a supervised classifier. The installed language and speech models are externally pretrained. The evaluated cohorts and manual limits are recorded separately from the demo. [Viva walkthrough](../final/DEMO.md) · [Academic deliverables](../final/README.md)

## 16F · Production regression and publication

The full suite passed 128 backend tests with the existing Starlette warning, and 21 frontend tests passed. Strict TypeScript and the production build passed. The native OCR test now waits for all three subprocess-backed PDF pages to finish indexing under load. This changes the test wait only.

The standalone candidate was set up from a new checkout whose path contains spaces, invoked from the parent directory. Before setup, the launcher gave the missing-environment error. Setup created a new virtual environment and built its own frontend. The second invocation reused both lock installations. The fresh checkout had no copied personal data or provisioned media. The published runtime files match the independently built candidate. This was a fresh checkout on the existing Windows machine.

| Final publication gate | Status |
| --- | --- |
| Production build and regression | PASSED |
| Fresh Windows checkout | PASSED |
| GitHub code publication | PASSED at the audited implementation commit [ba10988](https://github.com/Trunal2005/ACTOVYN/commit/ba10988fa3a57f3eb441f4defa45b0ff1431433c) |
| Optional media missing state | PASSED in the built app without external requests |

The remaining acceptance work is limited to the manual user checks and independent annotation listed above. [Manual steps](../final/MANUAL_ACCEPTANCE.md) · [Detailed test report](../../TEST_REPORT.md)

## Zero-Cost Compliance Report

Additional expenditure and mandatory runtime expenditure were both ₹0. No dependencies, model weights, fonts or externally sourced assets were added. Setup installs existing pinned Python and npm manifests in the selected checkout. Existing PowerShell, Python, Node, Chromium, Ollama, Whisper and Tesseract provided the local runtime and test tools. Existing public release files were reused and checked against their fingerprints. No billing, payment details, paid API, cloud inference or new hardware were used. The portable package and new model training were deferred. [ACTOVYN budget and dependency policy](../../ZERO_COST_POLICY.md)
