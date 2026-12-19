# Part 22 product experience

## Implementation

The landing page now includes direct links to ten workspace modules, an evidence-to-action walkthrough, a research entry point and a footer. The existing interactive VYN illustration, local information dialogs and launch/demo actions remain available. VYN's idle and working articulation has finer breathing, gaze, asymmetric posture and blink changes. The workspace composer, evidence inspector, execution timeline and ScreenCoach guidance receive scoped refinements.

MeetingFlow provides a demand-loaded amplitude display from the selected persisted audio recording. The native audio decoder stays local. For long recordings or unknown response lengths the display is unavailable and native playback continues. The Model Lab frozen risk and coverage table includes native coverage meters. Existing verifier and write approvals are preserved.

See [UI audit](PART_22_UI_AUDIT.md), [motion system](PART_22_MOTION_SYSTEM.md), [performance](PART_22_PERFORMANCE.md) and [research](../research/PART_22_UI_RESEARCH.md).

## Acceptance matrix

| Area | Status | Evidence or limit |
|---|---|---|
| Landing page | PASSED | Product sections and actual module links implemented |
| Workspace overview and navigation | PARTIAL | Composer emphasis and existing navigation retained; broader redesign limited |
| VYN appearance and motion | PARTIAL | Existing rig and procedural improvements; no new 3D mesh or animation asset |
| Action Agent | PARTIAL | Existing event timeline has stronger rail and latest event accent |
| Documents | PARTIAL | Evidence inspector accent; existing retrieval semantics |
| MeetingFlow | PARTIAL | Actual recording amplitude display; no new live microphone meter or speaker model |
| ScreenCoach | PARTIAL | Explicit frame-review guidance |
| Repository and architecture | PARTIAL | Existing visualization retained |
| Model Lab | PARTIAL | Native meters use frozen evaluation coverage |
| Artifact Studio, Teach Once, Memory, Settings | PARTIAL | Existing interfaces retained |
| Physical microphone, native screen sharing, independent usability | BLOCKED | Physical acceptance and independent reviewers unavailable |
| Short preview and historical demo video refresh | DEFERRED | Existing videos retained as earlier interface footage |

## Zero-Cost Compliance Report

- New dependencies and services: none.
- New downloaded models or third-party assets: none.
- New screenshots: locally captured from ACTOVYN's existing assets and synthetic demonstration, under the project license.
- Native browser audio decoding, CSS, HTML meters and existing React/Three.js rendering use already installed runtime capabilities.
- Cloud rendering, subscriptions, additional hardware, trials, billing and payments: none.
- Actual additional expenditure: ₹0.
- Mandatory additional runtime expenditure: ₹0.

## Executed regression evidence

- Frontend build and typecheck passed. Vitest passed 22 tests in 8 files.
- Backend suite executed 138 tests, with 137 passed and one failed. The native scanned-PDF provenance test also failed on targeted retry while other processes were active. Direct extraction of the exact same synthetic test PDF subsequently returned "Daily Dispatch Tuesday" with page 1, Tesseract method, confidence 96.7 and a bounding box. The intermittent regression is recorded; no backend changes were made.
- Browser visual matrix passed all 90 before and 90 after viewport captures. After capture recorded no page errors, no external requests, no horizontal overflow and at most one canvas. Timing and bundles appear in the performance report.
- All seven requested production URLs returned HTTP 200 after launching the existing production service.
- README validation passed with 12 screenshots and both historical video references.

- Direct browser interaction passed: ten capability links, navigation to MeetingFlow, 64 decoded amplitude bars on the seeded audio, and nine frozen coverage meters. [Actual waveform](../screenshots/part22-waveform.webp) · [Actual coverage display](../screenshots/part22-model-coverage.webp).

- Existing independent browser acceptance also passed on ten routes and 30 narrow reflow checks, including Search Workspace focus containment and Escape dismissal. Live AVE returned supported with deterministic agreement and research-only activation. No outside requests or browser errors.
- Publication scanner audited the final 654-file staged tree using the existing checks and a batched Git blob reader. Zero findings. Frozen ML files and trained weights have no staged changes.
- After all competing browser and publication processes finished, the scanned-PDF test passed alone (3.22 s). A fresh complete isolated backend run passed all 138 tests in 41.25 s, with one existing Starlette deprecation warning. Earlier transient failure and its successful reproduction are retained above.
