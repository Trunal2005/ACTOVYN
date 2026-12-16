# Part 08 baseline audit

Reviewed the local instructions, policy, architecture, history, current design, browser suites and startup scripts. Git reports that this workspace has no repository metadata. The frontend, backend and dedicated model listener answered on localhost. Baseline screenshots and computed typography are stored under `test-output/part-08/before/`. Captures used the installed Chromium and blocked external browser requests.

| Priority | Finding | Decision |
| --- | --- | --- |
| High | Workspace headings use -0.046em tracking and 1.1 line height. Primary controls and secondary text frequently drop to 11px. The hierarchy is compressed despite the local variable font. | Establish shared type roles, larger controls, calmer surface hierarchy and explicit Devanagari/system monospace fallback. |
| High | Overview uses three mutually exclusive context booleans and an ambiguous module selector labeled “Draft context.” Selecting that label does not attach real evidence. | Use a single context view with clear, existing scoped pickers. Keep request handoff separate from actual attachments. |
| High | The landing dialog labels every capability Planned. Teach Once and Artifact Studio are the only generic planned pages. | Correct capability descriptions, keep routes, and provide bounded, genuinely working interactions. |
| High | Action Agent places selectors before the request. ScreenCoach combines OCR and the answer in one evidence panel, and exposes the browser's raw file control. | Prioritize the request, progressively disclose context, and separate screen preview, answer and evidence. |
| High | The previous holdout missed the routing target. No natural Hinglish evaluation or native display/window certification exists. | Preserve measured baselines. Keep research failures and unverified coverage in the ledger. |
| Medium | Settings and module navigation compete with backend and model details at narrow widths. | Reduce global status to actionable names and add a keyboard-searchable navigation dialog. |
| Medium | Knowledge, repository and meeting code is imported into the initial workspace chunk. The lazy Three.js renderer triggers the Vite size warning. | Split route entry points without changing rendering semantics. Measure vendor and entry chunks separately. |

Before changing code, the previous Part 07B record showed 88 backend tests, 18 frontend tests, 485.71 kB initial JavaScript, 540.10 kB lazy renderer, and 96/108 exact held-out routes. These are historical readings to compare with current runs.
