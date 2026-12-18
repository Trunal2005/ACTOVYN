# ACTOVYN local release acceptance

## Part 21 current acceptance

The latest acceptance matrix and observed defects are recorded in [Part 21 results](../development/PART_21_PROGRESS.md). The [model inventory](MODEL_INVENTORY.md), [real-world checks](REAL_WORLD_TESTING.md), [performance measurements](PERFORMANCE_REPORT.md), [security review](SECURITY_REVIEW.md) and [known limitations](KNOWN_LIMITATIONS.md) supersede earlier status where relevant. Independent review, physical input and native accessibility remain user action required. The results below are the previous release snapshot.

**Core release ready with explicit manual acceptance pending.** The built UI and API run on a single IPv4 loopback origin. Each verification row defines its measured scope.

| Surface | Status | Observed scope |
| --- | --- | --- |
| Landing, workspace, Settings and VYN | PASSED for browser smoke | Built frontend, 15 routes across four widths, short-viewport sidebar, keyboard view activation and 200% CSS reflow on sampled views. VYN slept, woke and greeted in browser frames. |
| Document Intelligence and Intelligent Memory | PASSED for scoped operations | Local document upload, persisted passages, verified evidence read, and separately approved memory with database read-back. |
| GitHub Intelligence and Architecture Analyzer | PASSED for local snapshots | Local import, stored snapshot, static import relationships and cached Git bundle patch. An optional public refresh was outside the offline production run. |
| MeetingFlow and ScreenCoach | PASSED for synthetic native providers | Local WAV transcription with timestamp and review gating. Screenshot OCR, submitted redaction pixels, real browser-tab capture, pause, changed-frame invalidation and track release on Stop and navigation passed. Native Windows chooser and physical microphone remain open. |
| Action Agent and Teach Once | PASSED for scoped workflows | Six registered workflows, four confirmed approval consumptions, zero unauthorized writes or duplicate consumptions in the isolated effect regression. Browser template replay rejected a stale approval and required confirmation for the new payload. |
| Smart AI Engine and Model Lab | PASSED for local availability and navigation | Runtime provider readiness, frozen research display, model settings, keyboard tab selection and width checks. The pinned Qwen returned the expected advisory label on 14 scoped reads and the compiled contracts matched all 14. |
| Experimental assisted reads | PARTIAL | No observed read loss or unauthorized effects in either matched cohort. Independent annotation remains open. Default routing stays hybrid. |
| Artifact Studio | PASSED for storage and export | Browser revision restore and six downloadable formats. The submission report produced five export formats plus an eight-slide editable presentation. Parsers, charts, inert spreadsheet strings and saved digests were verified. Office layout remains open. |
| Production startup and data recovery | PASSED for verified scenarios | Repeat start, graceful release stop, restored startup and ordinary startup. A backup and restore preserved three original documents, revision 3 and the exact saved PDF digest. A different collection returned HTTP 404. The backend suite checks interrupted agent approval and knowledge recovery. |
| Security and offline behavior | PASSED for tested boundaries | Trusted Host rejects foreign Host, scoped read and restored export reject cross-collection access, assisted rejections create no run or approval, unknown API and asset paths return 404. Browser suites blocked external HTTP(S) and recorded no external requests during tested workflows. |
| Native accessibility and interaction coverage | USER ACTION REQUIRED | The browser and test environment verified representative reflow, focus, actions and fallback states. Native Windows picker, microphone, Narrator, native zoom, Office renderer tests and exhaustive control permutations remain open. |
| Natural mixed-language speech and LLM adapter | DEFERRED | Existing speech provider stays supported with review gating and published diagnostic limitations. No new model or adapter was trained. |

The backend suite reported 120 passes with one existing Starlette deprecation. The frontend suite reported 21 passes. TypeScript and the production build passed. The existing 540.10 kB renderer retains the Vite chunk-size warning. Backend (local run evidence) · Frontend (local run evidence) · Build (local run evidence)

Production recapture (local run evidence) · Browser workflows (local run evidence) · Native providers (local run evidence) · Tab capture (local run evidence) · Recovery (local run evidence) · Submission validation (local run evidence) · Verified URLs (local run evidence) · [Manual checks](MANUAL_ACCEPTANCE.md)
