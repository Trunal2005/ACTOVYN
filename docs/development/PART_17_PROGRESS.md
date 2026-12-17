# Part 17 quality and portfolio audit

## 17A · Source safety and baseline

The canonical Git checkout, local main, remote main, and release candidate 2 started this audit at b0a4fe4f779389387877124071c82a44d65146cd. Production reported the personal profile on port 8000 and the synthetic profile on port 8013. Verified with git status, git branch -vv, git log, git ls-remote, gh release view and the production release status endpoint. The canonical checkout supplies frontend source and build. The ignored per-checkout path configuration points to the existing private store, installed providers and provisioned demo media. The dedicated Ollama instance holds its own model catalog.

The existing tracked scripts and workstation script tree were searched for recursive cleanup. File cleanup uses scoped generated files or temporary directories. The workstation test-output/part-14/publication directory is the canonical source, build and Git history and must be excluded from any outer test-output cleanup. Keep it in place for the present release. To migrate later, clone verified main outside the output tree, copy only its ignored path configuration, build independently, stop the original owning launcher, start the new checkout and verify both profiles. Keep the original checkout until ownership and all data pointers are confirmed.

## 17B · Confirmed defect

| Priority | Control | Reproduction and cause | Fix |
| --- | --- | --- | --- |
| P1 | Landing documentation on the synthetic instance | Open Documentation on port 8013. The action targets port 8000 because the personal origin was hard-coded. | Resolve the API documentation relative to the current origin. Browser acceptance checks both production profiles. |

## 17D · Landing clarity

The hero now names documents, meetings, code and screen evidence and leads with the existing ACTOVYN tagline. The established layout, colors, typography, procedural VYN and main actions are retained.

## 17C · New synthetic inventory scenario

An isolated inventory collection on port 8013 held a requirements file, bug report, unrelated parking document, two Python files and a maintenance transcript. The real backend indexed the sources, cited the reorder threshold of 24 units against the scoped requirement, and abstained on the unsupported approver question. Qwen extracted the meeting action. A static relationship linked the inventory modules. An ambiguous request returned clarification. The exact local draft approval produced one persisted draft and one approval consumption, which were read back separately. Artifact Studio generated a PDF whose contents and download hash were verified. The template replay produced a new preview and waited for fresh approval. The run, draft, artifact and template identifiers are in local synthetic evidence under the Part 17 output folder.

## 17E · Public presentation and review

The README foregrounds the real desktop landing hero and links the full and mobile captures. Its gallery uses verified synthetic records. The architecture, Windows setup, six registered workflows, model provenance, benchmark limits and release status are documented with public links. The independent review tool prepares a blank worksheet from the frozen cases, preserves the original labels separately, and scores only after submission. [Reviewer package](../final/INDEPENDENT_REVIEW.md)

## 17F · Current regression

Executed the full backend suite and saw 128 passed with one existing deprecation warning. The frontend suite passed 21 tests. The strict TypeScript and Vite build passed with the existing large-renderer-chunk warning. The playable video regression checked both cuts, same-cut chapter selection, offline network boundaries, captions, seeking, fullscreen and mobile layout. Public release assets returned HTTP 200 and their hashes matched the pinned manifests. Fifteen production route refreshes loaded their headings and local fonts without page errors. The ₹0 setup and runtime retain the existing dependency locks.

| Surface | Status | Evidence or boundary |
| --- | --- | --- |
| Canonical source safety | PASSED | Located owned services and added the workstation cleanup exclusion marker. Migration was deferred. |
| Installation and shutdown | PARTIAL | Provider diagnostics and repeat start checked. The recovery test server stopped cleanly. Fresh installation and the full launcher cycle were verified in Part 16. |
| Provider readiness and core workflows | PASSED | Current tests, local provider inventory and the new inventory scenario. |
| Documents and actual persisted effects | PASSED | Scoped citation and abstention, exact approval, separate SQLite effect and approval read-back. |
| MeetingFlow | PARTIAL | New transcript analysis and review. Physical recording remains open. |
| ScreenCoach | PARTIAL | Local provider status and automated tests. Native capture remains open. |
| Repository and architecture | PASSED | Stored snapshot and source relationship on a different synthetic project. |
| Memory and Teach Once | PASSED | Unit/integration suite plus live template replay awaiting fresh approval. |
| Artifact Studio | PASSED | Actual saved revision and hash-verified PDF download. |
| Model Lab and VYN | PARTIAL | Real scored diagnostic and actual landing WebGL. Full animated state permutations were outside this capture suite. |
| Product videos | PASSED | Local browser playback and existing public downloads. |
| Accessibility | PARTIAL | Landing reflow across seven viewports, keyboard dialog dismissal and focus return. |
| Physical microphone, Windows picker and Narrator | USER ACTION REQUIRED | Use the synthetic workspace and manual instructions. |
| Office rendering | PARTIAL | Native Word and Excel produced 1 and 3 rendered PDF pages, respectively, and PowerPoint exported 3 slide images. The short synthetic sample passed visual inspection, and Excel saved and reopened a change to a disposable workbook copy. Complex layouts remain open. |
| Independent evaluation | USER ACTION REQUIRED | The blind reviewer package is ready. |
| Landing page, screenshots and README | PASSED | Real profile-specific browser checks, gallery and relative-link validation. |
| Recovery | PASSED | The synthetic backup retained 17 originals. The restored server read back the approved inventory draft and showed the missing-media state without external requests. |
| GitHub publication | PASSED | Verified remote main and all eight images. Chromium visibly rendered the hero and the Mermaid diagram in the public README. |
| Production build and regression | PASSED | 128 backend and 21 frontend tests plus strict TypeScript and production build. |

[Manual acceptance worksheet](../final/MANUAL_ACCEPTANCE.md) · [GitHub public main](https://github.com/Trunal2005/ACTOVYN/tree/main) · [Public RC2 release](https://github.com/Trunal2005/ACTOVYN/releases/tag/v0.1.0-rc.2)

## Zero-Cost Compliance Report

Additional expenditure and mandatory additional runtime expenditure were both ₹0. The assets are eight original screenshot captures of the running ACTOVYN interface using its existing procedural artwork and licensed local fonts. The existing Chromium, Playwright, Pillow, Windows runtimes, native providers and GitHub public repository were reused. New packages, pretrained weights, paid services, hosted inference, billing activations and hardware purchases each totaled zero. The existing project licensing and asset notices apply. [Licensing](../../LICENSING.md) · [Third-party notices](../../THIRD_PARTY_NOTICES.md)
