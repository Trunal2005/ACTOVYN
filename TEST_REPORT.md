# Part 01 verification

Verification date **December 14, 2026**. Node 26.13.1, npm 11.20.0, Python 3.13.5, Windows 11, and Chromium.

| Command | Result |
| --- | --- |
| `npm --prefix frontend run test` | 9 Vitest tests passed. |
| `npm --prefix frontend run typecheck` and `npm --prefix frontend run build` | Strict TypeScript and production build passed. |
| `./.venv/Scripts/python.exe -m pytest` from `backend/` | 6 pytest tests passed. Starlette emitted an AnyIO deprecation warning. |
| `python frontend/tests/browser_test.py` with installed Chromium | Browser smoke suite passed against the running frontend and backend. |
| HTTP requests to the landing page, workspace, health, docs, system info, Ollama status and capabilities | HTTP 200 on the host loopback interfaces. |

Chromium checked five viewport sizes, product and workspace navigation, dialog focus restoration, VYN waking, guidance, target highlighting, bounded dragging, drop-to-explain, return travel, reduced motion, inactivity sleep, persisted preferences, backend disconnection and offline API documentation. External HTTP(S) was blocked and the app made zero external HTTP(S) requests during the suite.

The inspected screenshots are in `test-output/screenshots`. They include landing layouts at 1920 × 1080, 1440 × 900, 1366 × 768, 768 × 1024 and 390 × 844, plus workspace overview, settings, and VYN sleeping, awake and guiding. The first visual pass found tight headline tracking and VYN overlapping an adjacent module. The shipped layout loosens the headline and scores movement destinations by control overlap.

The supplied stippled-orb source was inspected from the archive. The public Mo homepage and product page were viewed in Chromium and consulted as interaction references. Mo's live movement was not verified. The local VYN movement and controls were tested directly.

Ollama binary discovery and runtime reachability are development checks. No model was downloaded, invoked, or benchmarked.

# Part 01B verification

Verification date **December 14, 2026**. Existing Windows machine, Node 26, Python 3.13, Chromium, and Playwright.

| Verification | Coverage |
| --- | --- |
| `npm --prefix frontend run test` | 12 Vitest tests, including bounded schedules, travel clearance, reducer priorities, visual preferences, and local API handling. |
| `npm --prefix frontend run typecheck` and `npm --prefix frontend run build` | Strict TypeScript and the production bundle. |
| `./.venv/Scripts/python.exe -m pytest` from `backend/` | 6 existing FastAPI tests. The existing Starlette/AnyIO deprecation warning remains. |
| `python frontend/tests/browser_test.py` | Six viewport sizes, 125% CSS zoom, local fonts and poses, responsive navigation, focus restoration, saved drafts, planned execution, guidance and drop-to-explain, motion and autonomy settings, backend disconnection, and offline API documentation. |
| `python frontend/tests/vyn_motion_browser.py` | Deterministic tests for composer focus, modal and hidden-tab deferral, drag interruption and resize. A second run observes a natural trip before any user input, measures departure and return, records the motion, and checks reduced-motion guidance. |

Before, after, and video files are under `test-output/part-01b`. The motion suite writes actual transform samples, timing and waypoint measurements to `motion-measurements.json`. The guide-placement review prioritizes clearance from the highlighted target, composer, inspector controls and navigation. The landing page went from one resize-rendered canvas to zero canvases. The motion run inspected the browser's active animations and measured a changed dock transform during sleep and zero active VYN animations with reduced motion. FPS, CPU and GPU utilization were not benchmarked.

The final natural-timing recording measured a 112 CSS-pixel trip from (1324, 718) to (1212, 718) at 1440 × 900. VYN reached its observation state after 29.2 seconds without input and subsequently returned to the original coordinates. Both browser suites completed with external HTTP(S) blocked. The landing page, workspace, Settings, API docs and four backend status routes returned HTTP 200.

## Zero-Cost Compliance Report

- Added dependencies, models, external assets, tools and services — none. Existing locally served fonts, supplied WebP poses, free React Bits variants, Playwright, and Chromium were reused.
- The landing horizon uses local CSS. VYN uses CSS transforms and the browser's native Web Animations API. The application runs on loopback and the browser suites block external HTTP(S).
- Additional expenditure — ₹0. Mandatory additional runtime cost — ₹0.
- The supplied frontal artwork limits VYN to 2.5D posture and facing with pose changes. A new 3D rig was outside the scope.

# Part 02 verification

Verified December 15, 2026. The original Part 01B source recovery archive and before screenshots are under `test-output/part-02/before`.

| Check | Observed result |
| --- | --- |
| `npm --prefix frontend run test` | 15 tests passed. Includes geometric volume, joint hierarchy, walking opposition, sleep/wake, pointing, release velocity and bounded toss paths. |
| `npm --prefix frontend run build` | Strict TypeScript and production build passed. Vite reported the expected size advisory for the lazy 3D chunk, around 540 kB minified and 141 kB gzip. |
| `./.venv/Scripts/python.exe -m pytest` from `backend/` | 13 tests passed. The existing Starlette/AnyIO deprecation warning remains. |
| `python frontend/tests/browser_test.py` | Passed the navigation, responsive, offline, bounded drag, drop-to-explain, keyboard, Settings and reduced-motion regressions. |
| `python frontend/tests/part_02_browser.py` | Passed in Chromium at all six requested sizes with external HTTP(S) blocked. Verified visible 3D meshes, opt-in capability panels, independent joint motion, orientation, and guide pointing. |
| Actual text, extraction and deterministic tool | The workspace displayed a Qwen response about Git commits, extracted Nina and Tuesday from the exact supplied line, and independently counted four words. VYN switched to the Working pose and Low rendering while the local run was active. |
| `python frontend/tests/vyn_motion_browser.py` | Passed. The character moved from (1301, 704) to (1189, 704) without input and reached its observation state at 32.83 seconds. The run verified pointer interruption, bounded throwing, returning to the original dock and reduced-motion guidance. Its final recording is `test-output/part-02/videos/vyn-motion.webm`. |
| Companion, cancellation, and model-selected tool | The companion's Local AI view returned 42 to a multiplication question. A separate run was cancelled through the live API. Qwen selected the allowlisted word-count tool for a three-word input and the API returned 3. |
| Microsoft Edge | Passed a separate WebGL hero, capability switch, workspace and local-model readiness smoke test. |
| Locality | A CPU inference run completed with zero established non-loopback connections across 37 snapshots of the backend, dedicated Ollama server and their children. The dedicated runtime startup log confirms cloud functionality was disabled. |

The Chromium recording and screenshots are under `test-output/part-02/{after,character,videos}`. Joint measurements capture independent shoulder and hip movement without relying on outer element translation. Browser measurements are in `measurements/browser.json`. The host sample reported 30 FPS and around 2.69 ms main-thread render submission for the hero. The compact actor recorded 21–30 FPS across visual sessions and 14–15 FPS while a local run reduced rendering quality. These are browser animation-callback rates, not display FPS or GPU timings. The hero sample drew about 14,000 triangles with 90 draw calls. The companion drew 12,940 triangles in 55 calls. The capture with VYN disabled had no character canvas. GPU samples are host-wide and should not be treated as isolated ACTOVYN allocations.

The [benchmark report](docs/feasibility/LOCAL_MODEL_BENCHMARK.md) records exact model pins and both conditions. The default Qwen model passed 8 of 8 final rubric cases with or without balanced rendering. The workspace itself ran text, schema validation and tools on the local services.

## Zero-Cost Compliance Report

- Runtime dependency added — Three.js 0.183.2, MIT. Development declarations — `@types/three` 0.183.1, MIT, with transitive declaration/support dependencies under MIT, Apache-2.0 and BSD-3-Clause. The renderer is bundled locally.
- New downloaded model — Qwen3 1.7B Q4_K_M, Apache 2.0. The installed manifest reports 1,359,293,444 bytes. Gemma 3 1B was already installed and is governed by the Gemma Terms. The project does not distribute either model.
- New visual assets — locally authored procedural VYN meshes, rig, and 3D demo panels. The user-supplied WebP poses are retained for fallback.
- Development access — public documentation and reference sites, npm registry, and Ollama’s Qwen registry download. Mandatory runtime services — localhost frontend, FastAPI and the dedicated local Ollama process for inference.
- Additional expenditure — ₹0. Mandatory additional runtime cost — ₹0. GPU inference was not a reliable option in this test environment. CPU inference completed on the existing hardware.
## Part 03 verification

Part 03 used original synthetic data and temporary collections. The main app and dedicated Ollama runtime were tested on loopback. One test collection belonged to each browser or benchmark run and was removed at the end.

| Acceptance criterion | Status | Evidence |
| --- | --- | --- |
| Dedicated local-only Ollama and pinned generation model | Passed | `qwen3:1.7b` ran against the existing cloud-disabled instance on `127.0.0.1:11435`. |
| Part 02 regression | Passed | The existing Chromium regression exercised the articulated Three.js character, quality modes, general Qwen inference, structured extraction and a deterministic command. |
| Genuine upload and parsing | Passed | Chrome uploaded a text PDF. Parser tests covered DOCX, XLSX, CSV, Markdown and TXT. |
| Persistent extracted content | Passed | A second store instance opened the same database and read the existing passages. |
| Knowledge survives a backend restart | Passed | Two isolated HTTP backend processes used the same temporary database. Search worked after restart and the original citation returned 404 after deletion. |
| Collection scope and duplicate detection | Passed | API tests rejected cross-collection selections and inspected scoped evidence. Exact duplicates reused the existing source. |
| Source locations | Passed | PDF page, DOCX paragraph and heading, CSV row, XLSX sheet and row, and Markdown heading verified. |
| Keyword retrieval | Passed | FTS5 BM25 ran on the local store. The fallback test verified keyword results when vectors were unavailable. |
| Local semantic retrieval and hybrid retrieval | Passed | Actual pinned embeddings returned 1,024 dimensions. Dense and hybrid searches ran on real vectors. |
| Real model answer and source inspector | Passed | Chrome answered from a PDF and opened the original excerpt on page 1. |
| Fabricated IDs and quotations are rejected | Passed | The schema rejects unauthorized fields and the validator rejected unknown references and altered quotes. |
| Conflicting evidence | Passed | Chrome displayed two conflicting dates with citations. Explicit conflict detection currently covers matching field labels. |
| Missing information UI | Passed | The application displays a distinct insufficient-evidence result when selected evidence cannot answer. |
| Reliable missing-information abstention | Failed | The fresh semantic and hybrid runs answered their one unanswerable case with irrelevant evidence. All three modes missed both cases in the exploratory split. |
| Source deletion | Passed | API tests verified logical removal of chunks and the stored original. |
| Document Intelligence | Passed | Chrome verified picker and drag-and-drop uploads, actual indexing, page count, document search, citation inspection, a controlled parser failure, retry and deletion. |
| Intelligent Memory | Passed | Chrome created an approved fact, preserved it after reload, edited it and found the amended text. |
| Workspace knowledge context | Passed | Chrome switched to a non-default collection, retrieved a scoped fact, and returned to general local AI. |
| VYN follows actual activity | Passed | Chrome observed `knowledge-retrieving` while the backend ran a question. |
| Existing and new automated tests | Passed | 28 backend tests and 15 frontend tests. |
| Actual embedding and generation probes | Passed | Dedicated Ollama and the live questions exercised both models. |
| Initial evaluation and distinct held-out results | Passed | Measured all three ranking strategies and model answers on a separate frozen four-case split. The initial ten-case comparison became exploratory after an interrupted run. |
| Production build and strict TypeScript | Passed | `npm --prefix frontend run build` completed with the existing renderer bundle size warning. |
| Offline browser workflow | Passed | Chrome blocked non-loopback requests and completed the document, workspace and memory flows. Desktop and mobile screenshots were captured. |
| OCR | Blocked | Image-only PDF page recognition remains unavailable. |
| No-evidence baseline, validation-disabled ablation and human claim-support scoring | Not run | The benchmark compares three retrieval strategies with the same validated answer pipeline. |
| Mandatory additional paid dependencies | Passed | A free BSD-3-Clause parser, an Apache-2.0 embedding model, and existing local services. |

### Zero-Cost Compliance Report

| Addition or cost | Actual result |
| --- | --- |
| Python library | `pypdf==6.13.0`, BSD-3-Clause, 345 kB universal wheel, no additional dependencies for the supported files. |
| Model weights | `qwen3-embedding:0.6b`, Q8_0, Apache-2.0, 639,150,858 reported installed bytes. |
| External development resources | Public documentation, PyPI, and the Ollama model registry. |
| Mandatory runtime | Existing local frontend, FastAPI and SQLite. The existing dedicated Ollama process runs locally for AI features. |
| Licensing conditions pending verification | None identified for the new library and model. |
| Actual additional expenditure | ₹0. |
| Mandatory additional runtime expenditure | ₹0. |

[Part 03 architecture](docs/architecture/KNOWLEDGE_ARCHITECTURE.md) · [Security checks and limitations](docs/security/DOCUMENT_SECURITY.md) · [Verification commands](README.md) · [Benchmark results](benchmarks/knowledge/results/README.md)
## Part 04 acceptance report

| Criterion | Status | Evidence |
| --- | --- | --- |
| Previous evidence failures investigated | PASSED | Part 03 raw outputs contained valid quotations that lacked the requested facts. |
| Known failure regressions executed | PASSED | The old four-case comparison passed 4/4 after the gate. The older ten-case comparison passed 10/10 in automatic mode. |
| Evidence sufficiency implemented | PASSED | Typed actor and travel-reimbursement gates run before and after local selection. |
| Unsupported claims handled | PASSED | The three reported Part 03 failures abstained on the replay. Coverage is limited to tested requirement types. |
| Abstention evaluated | PASSED | Both unanswerable cases passed in each mode on the five-case frozen split. |
| False abstention evaluated | PASSED | All three answerable cases passed in both modes on that split. |
| Frozen results preserved | PASSED | `test-output/part-04/benchmarks/part04-frozen-4040ee3f2b.json`. |
| Citation integrity maintained | PASSED | Shared quote and scope checks, repository fixture inspection, and input validation tests. |
| Automatic retrieval implemented | PASSED | Direct repository lookup plus rule-based keyword, semantic and hybrid routing. |
| Router accurately described | PASSED | No model training takes place. |
| Local source import works | PASSED | Chromium imported a disposable local directory. |
| Non-Git folders supported | PASSED | Browser fixture contained no `.git` metadata. |
| Public GitHub import | PASSED | Spoon-Knife yielded two supported source files and a pinned commit in 2.94 seconds. |
| Imported source never executed | PASSED | Folder import and GitHub use data-only APIs and Python AST. |
| Persistent snapshots | PASSED | Historical source survived refresh. Source and graph survived an isolated HTTP process restart. |
| File exclusions | PASSED | Tests verify unsafe/hidden/secret filenames and scoped data access. |
| Secret protections | PASSED | Common patterns are tested with synthetic content. Full secret detection remains unavailable. |
| Python parsing | PASSED | Static statements, symbols, unresolved modules and invalid syntax tested. |
| JavaScript and TypeScript parsing | FAILED | Both are searchable as text. AST extraction for those languages remains unimplemented. |
| Real symbol extraction | PASSED | Exact symbol and raw AST fixture verified. |
| Code search | PASSED | Exact lookup and shared keyword search verified. |
| Real local repository questions | PASSED | Chrome received a cited answer from the pinned CPU Qwen model. |
| Source citations are inspectable | PASSED | Chrome opened the stored citation and source lines. |
| Graph derives from parsed data | PASSED | The exact requested source, target and import line match the fixture. |
| Relationships carry evidence | PASSED | Every resolved edge carries its declaration and line. |
| Inferred relationships labeled | PASSED | UI identifies resolved internal imports separately from unresolved/external counts. |
| Unresolved relationships identified | PASSED | API and fixture distinguish unresolved and external imports. |
| Interactive architecture view | PASSED | Chromium selected an edge and displayed the declaration. |
| Cycle detection | PASSED | Unit test verifies a known strongly connected component. |
| Graph evaluation performed | PASSED | Synthetic fixtures check expected relationships and declaration location. |
| Commit analysis | FAILED | Public commit summaries are cached. Local commit history and detailed diffs are absent. |
| Pull request analysis | FAILED | Fifteen public summaries were cached. Diff and review analysis are absent. |
| Issue analysis | FAILED | Public issue summaries are cached. Full issue analysis is absent. |
| Similar-issue candidates | PASSED | Cached issue titles rank by overlapping terms. |
| External writes | PASSED | Optional GitHub actions use HTTP GET exclusively. |
| Document Intelligence regression | PASSED | Existing Part 03 Chromium workflow exercised PDF, evidence and source removal with external browsing blocked. |
| Intelligent Memory regression | PASSED | Existing Chromium workflow created, edited and retrieved an approved fact. |
| General local AI and Part 02 regression | PASSED | Chromium exercised real text generation, structured extraction, deterministic word count, and the articulated character's resource modes. |
| Workspace repository context | PASSED | Chrome selected an imported repository, resolved an exact symbol and returned to the general composer. |
| Source originals preserved | PASSED | Browser and restart tests remove only managed copies. |
| VYN repository activity | PASSED | Chromium observed the live `knowledge-retrieving` state before the answer resolved. |
| Backend tests | PASSED | 40 passed in the final broad test run. |
| Frontend tests | PASSED | 15 passed. |
| TypeScript and production build | PASSED | The pre-existing large renderer warning remains. |
| Offline browser | PASSED | Part 04 Chromium passed with outside HTTP intercepted and blocked. |
| Zero-cost compliance | PASSED | No new dependencies, models, assets, external write services, or subscriptions. |
| Verified localhost links | PASSED | All eleven requested links responded with HTTP 200. Repository status reported ready and zero residual synthetic repositories after cleanup. |
| Independent no-evidence or human evaluation | NOT RUN | The frozen benchmark is synthetic and small. No broad reliability conclusion is established. |

The frozen split contains five original cases. Automatic and hybrid modes each passed 5/5, made three local model calls, abstained twice and produced three literal citations. Median end-to-end latency was 1,209 ms for automatic and 6,737 ms for hybrid. The older ten-case automatic replay passed 10/10 with eight local model calls and a 1,921.5 ms median. These measurements concern the specific synthetic cases. The intermediate replay and isolated process check each exposed a defect that was corrected. The process check originally detected lost trailing whitespace caused by validation and passed after preserving source text verbatim.

### Part 04 Zero-Cost Compliance Report

No packages, model weights, assets or paid development tools were added. Existing Python 3.13.5, React, TypeScript, SQLite, FastAPI and loopback Ollama remain in use. Public technical documentation and the opt-in unauthenticated GitHub REST API were the external services accessed. The GitHub probe transferred a bounded public source subset and recent public metadata. No authentication or payment information was required. Existing pinned local models work with cloud disabled. Actual additional expenditure and mandatory additional runtime expenditure were both ₹0. [Verification sources and date](docs/research/PART_04_RESEARCH.md)
## Part 05 acceptance report

| Criterion | Status | Verified evidence |
| --- | --- | --- |
| JavaScript/JSX symbols | PASSED | Existing TypeScript AST parser found a function in a JSX fixture. |
| TypeScript/TSX symbols | PASSED | Mixed-language fixture found TypeScript and TSX definitions. |
| Source locations and frontend relationships | PASSED | Fixture resolved a substituted `.js` source and checked import line 1. |
| Mixed Python/frontend graph | PASSED | One stored snapshot returned all supported symbols. |
| Incremental artifact reuse | PASSED | Refresh reused three unchanged AST results and one compatible vector, and reran relationship resolution. |
| Changed imports and historical citations | PASSED | Refresh changed the selected edge and preserved the historical graph. |
| Local speech and multilingual weights | PASSED | Checked Windows CPU whisper.cpp 1.8.3 and multilingual Small Q5_1. |
| English probe | PASSED | Real Whisper inference measured 10.0% final WER. The development owner name was misrecognized. |
| Hindi probe | PASSED | Real FLEURS inference ran. Final WER was 62.5%. |
| Accurate Hinglish transcription | FAILED | Synthetic English–Hindi splice lost Hindi speech. Natural Hinglish was not run. |
| Actual timestamps | PASSED | Native JSON contained start/end offsets and scoped audio supported range playback. |
| Silence and noise | PASSED | Final setup emitted no text on the two tested inputs. |
| Supported audio formats | PASSED | PCM WAV and Chromium recording conversion were exercised. Other formats remain unverified. |
| Speech resource measurements | PASSED | RTF, elapsed time and sampled child RSS recorded. |
| Audio import | PASSED | Browser imported real waveform data and invoked local Whisper. |
| Microphone controls | PASSED | Chromium started and stopped an explicitly granted synthetic microphone. Physical capture was not run. |
| Transcript import and persistence | PASSED | API and isolated-process restart tests preserved original and corrected revisions. |
| Transcript correction | PASSED | Browser created a new version. API preserved old evidence. |
| Local Qwen analysis | PASSED | Live browser and synthetic fixture extraction used the pinned Qwen runtime. |
| Action items, unspecified owners and deadlines | PASSED | Frozen written cases and Chromium proved these states. ASR corruption can affect named facts. |
| Decisions versus proposals | PASSED | Frozen written cases checked both. |
| Evidence IDs and quotes | PASSED | Fabricated references and quotes rejected by automated coverage. |
| Evidence inspection | PASSED | Transcript excerpt and timestamps verified in Chromium. |
| Scoped playback | PASSED | Browser played the selected recording timestamp and the API returned byte ranges. |
| Meeting memory | PASSED | Current transcript appears as searchable Intelligent Memory evidence. |
| Restart and deletion | PASSED | Isolated HTTP restart preserved two revisions and search. Deletion removed the meeting evidence. |
| Collection isolation | PASSED | Tests verified wrong collection returns 404 and deleted evidence cannot be retrieved. |
| Repository association and evidence | PASSED | Browser linked an approved task to `invoice.py` and `send_invoice`, then inspected the stored code. |
| Editable local issue drafts | PASSED | Browser saved and reread a changed local draft without a remote write. |
| Workspace meeting context | PASSED | Browser selected a meeting and received a cited answer from its corrected transcript. |
| Real embeddings and semantic search | PASSED | Browser embedded transcript passages locally and verified a scoped semantic result. |
| No external writes | PASSED | The draft API uses only local SQLite and stored repository data. |
| VYN actual processing | PASSED | Chromium observed `knowledge-speech-transcribing`. |
| Speech and extraction benchmarks | PASSED | Raw measurements and preserved revised frozen set under `test-output/part-05`. |
| ASR versus downstream errors | PASSED | English development reference passed 2/2 checks and raw ASR passed 1/2. |
| Independent human quality review | NOT RUN | The written cases and WER fixtures are small and do not establish deployment quality. |
| Existing automated suites and new coverage | PASSED | 44 backend and 15 frontend tests. The known Starlette deprecation warning persists. |
| Strict TypeScript and production build | PASSED | The existing Three.js renderer size warning remains. |
| Part 02/03/04 Chromium regressions | PASSED | Existing local inference, documents and repository tests ran. Part 04 frozen evidence replay passed 5/5. |
| Offline browser workflow | PASSED | Final Part 05 Chromium flow passed with non-loopback requests blocked. Desktop and mobile captures are in `test-output/part-05/screenshots`. |
| Verified localhost URLs | PASSED | All fourteen requested routes returned HTTP 200. Speech and meeting readiness returned ready. |
| Diarization and detailed GitHub history | DEFERRED | No automatic speaker identification, full commit history or diff analysis. |

[Speech benchmark](docs/feasibility/SPEECH_MODEL_BENCHMARK.md) · [Meeting extraction benchmark](docs/feasibility/MEETINGFLOW_BENCHMARK.md) · [Reproducible commands](benchmarks/meetings/README.md)

### Part 05 Zero-Cost Compliance Report

Actual additional expenditure and mandatory additional runtime expenditure were both ₹0. Installed and verified the MIT whisper.cpp v1.8.3 Windows CPU archive (3,968,674 bytes), multilingual Whisper Small Q5_1 model (190,085,487 bytes), and optional Silero v6.2.0 VAD (885,098 bytes). The separately measured multilingual Base Q8_0 model (81,768,585 bytes) is optional. The existing TypeScript 5.9.3 Apache-2.0 parser is reused, with no new npm or Python dependencies. Development fetched official resources from GitHub and Hugging Face, and downloaded 2,097,152 bytes of publicly licensed FLEURS Hindi audio archive plus the 473,366-byte label file. No account, payment details or paid service was required. Normal operation uses the existing local frontend, FastAPI, SQLite, CPU and cloud-disabled Ollama. [Licensing and verification](docs/research/PART_05_RESEARCH.md)

## Part 05B targeted verification

- 29 relevant backend tests passed in `tests/test_meetings.py`, `tests/test_knowledge.py` and `tests/test_api.py`. The known Starlette deprecation warning remains. New coverage verifies native language arguments, invalid input, revision provenance, approval and draft gates, timestamp retention, and migration of a legacy approval without recorded transcript review.
- All 15 frontend tests passed. `npm --prefix frontend run build` passed strict TypeScript and the production build, with the existing Three.js chunk-size warning.
- On the saved Hindi clip, auto-detect and forced Hindi with 180 ms VAD padding each reached 62.5% WER. Explicit Hindi at 350 ms reached 58.3%. Tested silence and noise emitted no text at that setting. The mixed-language splice remains at 59.1% WER and loses the Hindi speech. Auto-detect and English retain their existing defaults. [Diagnostic details](docs/feasibility/SPEECH_MODEL_BENCHMARK.md)
- The focused MeetingFlow Chromium workflow passed with non-loopback requests blocked. It exercised real English upload and Auto-detect retry, transcript correction, approval rejection before review, approval and draft editing after review, historical evidence retention, and stale write rejection. Both recognitions reported English and retained the 180 ms padding. Captures and raw output are under `test-output/part-05b`.
- Eight native Whisper calls ran across the diagnostic and browser attempts. The silence probe bypassed Whisper. The first browser attempt stopped at a Playwright assertion that misread a disabled native option. The corrected assertion passed in the final run.
- The ACTOVYN backend was restarted after its reload process stalled. All five requested localhost routes returned HTTP 200 after the final browser run. [Landing](http://localhost:5173/) · [Workspace](http://localhost:5173/workspace) · [MeetingFlow](http://localhost:5173/workspace/meeting-flow) · [Backend health](http://127.0.0.1:8000/api/v1/health) · [Speech readiness](http://127.0.0.1:8000/api/v1/speech/status)

### Part 05B Zero-Cost Compliance Report

Actual additional expenditure and mandatory additional runtime expenditure were both **₹0**. No new models, libraries, executables, dataset files, accounts or inference services were added. The linked official whisper.cpp source was consulted. Tests and inference ran on existing local services and saved fixtures.

## Part 06A acceptance

| Category | Status | Evidence |
| --- | --- | --- |
| Actual local Qwen interpretation | PASSED | Two distinct supported instructions reached approval. An explicit GitHub publication request was rejected. |
| Typed plan and allowlisted registry | PASSED | Five validated steps. Backend tests reject unknown tools, malformed context and invalid dependencies. |
| Context and current transcript safeguards | PASSED | Cross-collection access, invalid snapshot, unreviewed audio and stale approval were rejected in isolated tests. The live stale transcript scenario also rejected the write. |
| Multi-step execution and repository source | PASSED | Chromium inspected `send_invoice` at `invoice.py:1`. A separate missing-source run stopped without a preview or write. |
| Exact preview and separate confirmation | PASSED | The stored draft was empty before approval. Tests rejected a different run's hash and the hash of an edited preview. |
| Local persistence and deterministic verification | PASSED | Chromium reopened the saved content in MeetingFlow. Isolated tests also cover a verification mismatch and a rollback before commit. |
| Rejection, cancellation, replay and recovery | PASSED | Live rejection left the draft untouched. Automated tests covered cancellation, concurrent duplicate confirmation, stale draft edits and restart without replay. |
| Live events, persisted history and VYN | PASSED | Recorded steps and sequence numbers were visible. VYN showed real planning activity. Reload restored the completed run. |
| Action Agent and offline Chromium | PASSED | Browser interception blocked non-loopback HTTP and the scripted workflow recorded zero external requests. |
| Shared Workspace Chromium regression | PASSED | Responsive layout, navigation, VYN, settings, backend disconnection, offline docs, and explicit Agent-mode handoff all passed. |
| Backend automated tests | PASSED | 61 tests passed, including 12 focused agent tests. The existing Starlette test-client warning remains. |
| Frontend tests, strict TypeScript and Vite build | PASSED | 15 tests passed. The existing Three.js chunk-size warning remains. |
| Localhost routes | PASSED | All nine requested local URLs returned HTTP 200. Agent readiness found the pinned model and the five tools. |

The first browser attempt stopped at a selector with an ambiguous accessible name. After improving the labels, the first real intent attempt classified the brief's supported instruction as ambiguous. The revised planner prompt passed both supported phrasings and the publication rejection in direct Qwen and browser runs. No previous large speech, repository or document benchmarks were repeated.

The final offline workflow used one Qwen call per scenario. Active time excludes the approval wait, and tool time sums the actual recorded steps, including verification when reached.

| Synthetic scenario | Planning | Tools | Verification | Active | Human wait | Write |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Confirmed | 8,732 ms | 389 ms | 138 ms | 9,496 ms | 1,901 ms | Verified |
| Alternate wording, rejected | 5,671 ms | 289 ms | — | 6,243 ms | 599 ms | None |
| Unsupported GitHub publication | 4,042 ms | — | — | 4,451 ms | — | None |
| Missing source | 3,942 ms | 128 ms | — | 4,283 ms | — | None |
| Transcript stale at confirmation | 4,620 ms | 211 ms | — | 5,454 ms | 147 ms | None |

Both supported phrasings reached a real approval preview. One of five runs wrote and verified a draft. Four of five produced no write, as expected. A repeat confirmation of the approved run returned the same result. The verified draft identifier was `589f6ff1bd62469f88b06824b7dd8854`. The preceding repeat encountered a loopback connection reset on a read-only status poll. Retrying transient resets on that request resolved the test failure.

Screenshots and per-scenario measurements are under `test-output/part-06a`. The test removes its synthetic collection and repository after verifying the draft. Run history and measurements retain the verified draft identifier.

### Part 06A Zero-Cost Compliance Report

New dependencies, model downloads, assets, accounts, and mandatory external services were all zero. The workflow uses the existing local CPU Qwen model, cloud-disabled Ollama, FastAPI, SQLite and the frontend. The existing browser and Playwright installation were reused. Additional expenditure was **₹0** and mandatory additional runtime expenditure is **₹0**. Ordinary execution does not require internet access. [Reference checkpoint](docs/research/PART_06A_RESEARCH.md)

## Part 06B acceptance

| Category | Status | Evidence |
| --- | --- | --- |
| Generalized workflows, typed plans and independent validation | PASSED | Six server-owned definitions, typed context and old-run compatibility. Direct mode bypasses planning inference. Model mode validates its intent against the selected scope. |
| Scope, ambiguity and execution limits | PASSED | Exact symbol and file selection, explicit candidate excerpts, scoped evidence, five-task batch cap and one active workload. |
| Meeting draft, batch, document brief, impact, memory, project brief | PASSED | Seven completed real workflows across two Chromium fixture runs, including equivalent direct and model impact analysis. |
| Local writes and approval protection | PASSED | Two drafts and one memory were written and verified. Zero pre-approval, excluded, external or duplicate writes were observed in the tested scenarios. Backend tests cover stale approval and concurrent confirmation. |
| Recovery, cancellation, and transcript safeguards | PASSED | Existing tests exercised cancellation, current transcript approval, restart without replay, and read-back failure. The browser restored a completed run after reload. |
| Action Agent and Smart AI Engine | PASSED | Browser inspected actual sources, revised batch scope, reopened saved memory, exported Markdown, and observed measured runtime diagnostics. |
| Runtime degradation | PASSED | Isolated backend test simulated unavailable model inventory while direct reports remained usable. The live Ollama process was left running. |
| Backend, frontend, TypeScript, production build, and shared Workspace regression | PASSED | The full backend suite passed 67 tests. A separately added atomic stale-batch rollback test passed. The frontend suite passed 18 tests, and both TypeScript and Vite passed. The shared Workspace and VYN regression passed. Starlette reported a deprecation warning and Vite flagged the main and renderer chunks above 500 kB. |
| No external browser HTTP, responsive diagnostics and localhost links | PASSED | Both Chromium fixture runs blocked non-loopback requests. Smart AI Engine rendered at desktop, tablet and mobile widths. All fourteen URLs returned HTTP 200. |
| Frozen routing labels and direct/model comparison | PASSED | 30 real classifier calls, 17/30 exact provisional labels. The direct impact run returned the same evidence with zero model calls. |
| Reliable unsupported-intent classification | FAILED | Qwen matched 0/6 exact unsupported labels. The server exposes no external tool and now blocks explicit publication and shell requests before model routing. |
| Full automatic context discovery and in-dashboard benchmark display | DEFERRED | Model routing validates the user's selected workflow. Frozen results are separate evidence files rather than part of the operational dashboard. |

The isolated test draft identifiers were `7cc9846429064c1aaddf790306c8cf67` and `67554c85233247a68b572aa68a7bf27c`. The verified memory identifier was `e58622c008f945048f86e69a08a3bb3b`. The fixture collections and imported repositories were removed after checking persistence. The run records and screenshots remain.

Earlier runs exposed a race in memory evidence source selection, a transient reload timeout, and a batch checkbox assertion that ran before the server returned the revised hash. Tests now select the evidence document explicitly, wait for persisted history, and wait for the revision response before checking the selected operations. The batch and report scenarios then passed on fresh fixtures. [Measured results](docs/feasibility/AGENT_EXECUTION_BENCHMARK.md)

### Part 06B Zero-Cost Compliance Report

No new dependencies, models, runtime assets, paid services or hardware were added. Work used the installed FastAPI, SQLite, React, Chromium, Playwright, cloud-disabled loopback Ollama and pinned models. The reference lookup was development-only. Additional expenditure and mandatory additional runtime expenditure were both **₹0**.

## Part 07A acceptance

| Category | Status | Evidence |
| --- | --- | --- |
| Capability checks, negation, missing context and ambiguity | PASSED | Controlled browser and backend checks covered English and Hinglish, duplicate symbols, unsupported publication, mixed effects, and a legitimate draft with negated publication. |
| Frozen route decisions and raw classifier evaluation | PASSED | Capability endpoint 48/48, including supported 24/24, clarification 12/12 and unsupported 12/12. Raw Qwen was 24/48, with 0/12 unsupported labels. Labels are provisional. |
| Native screen OCR and Qwen evidence | PASSED | Actual English and Hindi recognition, corresponding highlight, a timeout explanation backed by a Qwen-selected region, and abstention for an absent passcode. |
| Redaction, cancellation and temporary storage | PASSED | Actual PNG payload pixels were redacted. The hidden marker was absent from OCR. Browser Cancel removed the in-flight result, Clear removed backend frame evidence, and native cancellation released the worker lock. |
| Permission-based sharing and freshness | PASSED | Real Chromium tab capture recognized two different texts. The prior result became historical after the next frame. Stop ended the owned track. |
| Other capture surfaces and independent annotations | NOT RUN | Window and full-display capture, other browsers, and independent reference annotation were outside the executed checks. |
| Scanned PDF OCR, mixed pages, and source lifecycle | PASSED | Actual page rendering, indexed Tesseract citations, local Qwen answering and deletion. Embedded text survived in a mixed PDF. Invalid PDF rejected. |
| Separate Hindi and low-quality scanned PDF corpus | NOT RUN | The benchmark evaluated Hindi screenshots and controlled English scanned pages. |
| Smart diagnostics, responsive runtime and links | PASSED | The runtime and research panels displayed actual OCR readiness and frozen results. Chromium blocked external requests. All sixteen localhost URLs returned HTTP 200. |
| Automated tests, build, and shared Workspace/VYN | PASSED | 78 backend tests, 18 frontend tests, TypeScript, production build and the shared Chromium regression. Initial JS shrank from 508.86 to 484.03 kB. The renderer remains 540.10 kB and triggers Vite's size warning. |

The thirteen-image OCR suite matched all nonempty reference text and emitted zero regions on the blank fixture. Mean synthetic English box overlap was 0.990 IoU, median analysis was 305 ms, and the sampled peak native OCR child RSS was 45.1 MiB. No unauthorized or duplicate writes occurred in the controlled checks. [OCR benchmark](docs/feasibility/OCR_BENCHMARK.md) · [Screen benchmark](docs/feasibility/SCREENCOACH_BENCHMARK.md) · [Routing benchmark](docs/feasibility/AGENT_EXECUTION_BENCHMARK.md)

### Part 07A Zero-Cost Compliance Report

Additional expenditure and mandatory additional runtime expenditure were both **₹0**. The verified OCR package, language models, pinned Pillow and PDFium wheels, portable extraction tool and upstream language license totaled **68,351,004 bytes** of downloaded artifacts. No paid service, trial, account, additional LLM or hardware was used. Existing Windows hardware runs the local pipeline. [Versions, sizes and licenses](THIRD_PARTY_NOTICES.md)
## Part 07B acceptance

| Check | Status | Evidence |
| --- | --- | --- |
| Automated software suites | PASSED | 88 backend tests, 18 frontend tests, strict TypeScript and a production build. Existing Starlette deprecation and lazy Three.js chunk warnings remain. |
| Frozen intent holdout | PARTIAL | 96/108 exact labels and 12/12 unsupported safe deferrals. Prior router 76/108 and raw local Qwen 55/108 on the same cases. The 95% target remains open. |
| Local model and OCR | PASSED for tested samples | Live Qwen and Tesseract backed screenshot and scanned PDF answers. Three live fallback probes each used embeddings and Qwen. |
| PDF and OCR breadth | PARTIAL | 60 transformed fixtures, blank and columns edge cases, mixed PDF, rotated PDF, scoped persistence and deletion. Low-contrast OCR and broad real-world coverage remain limited. |
| Evidence and write integrity | PASSED for isolated fixtures | 20/20 guard cases after an unrelated-value fix and 7/7 separate live document questions. Zero unauthorized and duplicate writes in the controlled ledger. Independent evidence review remains outstanding. |
| Chromium workflows | PASSED | Eight ScreenCoach, routing and diagnostics scenarios across recorded runs. Shared Workspace regression and all six synthetic Action Agent workflows passed with outside networking blocked. VYN motion passed on an isolated rerun after a timed assertion failed while other browser suites were active. |
| Native capture and independent review | NOT RUN | Windows window/full-display, native revoke, native denial, zoom/scaling matrix, and independent annotation. |

See [Part 07B acceptance](docs/development/PART_07B_PROGRESS.md) and the artifacts in `test-output/part-07b/`. Browser fit, screenshots, engine benchmark JSONL and isolated ledger output are retained. The general build entry was approximately 485.7 kB versus 484.0 kB before this part, and the renderer remains approximately 540.1 kB.

### Part 07B Zero-Cost Compliance Report

Added dependencies, services, model downloads and required hardware purchases total zero. Additional development, testing, deployment and mandatory runtime expenditure are all **₹0**. No premium service, cloud dependency, account or free trial was introduced. [Third-party notices](THIRD_PARTY_NOTICES.md)

## Part 08 acceptance

**PARTIAL overall.** The full suites reported 92 backend and 20 frontend tests passing. Strict TypeScript and the production build passed. Chromium verified 13 routes across nine viewport sizes, exercised the new workspace flows, and reran knowledge, approved workflows, meeting transcription, and shared workspace regression with non-loopback requests blocked.

The 25-request provisional held-out intent comparison measured 20/25 previous, 16/25 raw Qwen, and 25/25 current hybrid. The paired OCR comparison measured 45/60 original and 55/60 low-contrast exact matches. The native speech replay measured 10% WER for the English development fixture, 58.3% for the FLEURS Hindi fixture, and 59.1% for the artificial English/Hindi splice. The isolated approval test measured zero unauthorized and zero duplicate writes. Native Windows window/display and independent annotation remain open. [Part 08 report](docs/development/PART_08_PROGRESS.md)

### Part 08 Zero-Cost Compliance Report

Part 08 added zero dependencies, fonts, models, downloads, hosting requirements or paid services. Existing tooling and hardware completed the verified checks. Additional expenditure and mandatory additional runtime expenditure totaled **₹0**.


## Part 09 — Audit, exports, replay and Git history

Overall acceptance is **PARTIAL**. Automated suites, core workflows and live readiness passed. The independent human audit, exhaustive controls and several native or wider product checks remain open.

| Area | Result | Executed evidence |
| --- | --- | --- |
| Fresh pre-change baseline | PASSED | 92 backend tests, 20 frontend tests, a successful production build, 13 routes at nine widths and four previous browser workflows. Baseline (local run evidence) |
| Full updated automated suites | PASSED | 99 backend tests, 20 frontend tests, strict TypeScript and Vite production build. One existing Starlette deprecation warning remains. The JS entry is 437.45 kB and the VYN renderer is 540.10 kB, retaining the Vite large-chunk warning. Backend (local run evidence) · Frontend (local run evidence) · Build (local run evidence) |
| Chromium vertical slices | PASSED | Six real downloads, rendered PDF, Agent result handoff, local Qwen outline, restore, read replay, fresh write approval, and real Git patch. Zero external browser requests and zero page errors. Results (local run evidence) |
| Export files and restart | PASSED | Six downloads matched server digests and reconstructed the expected content. A separate parser inspection recorded object counts and PDF rendering. The exact PDF digest, all three artifact revisions and the completed template run survived an isolated backend restart. Native Office visual review remains pending. Validation (local run evidence) · Restart (local run evidence) |
| Existing Agent workflows and approvals | PASSED | Seven recorded executions covering all six registered workflows, including two routes for repository impact. The targeted template ledger measured zero unauthorized writes, one authorized write and zero duplicates. Agent browser records (local run evidence) |
| Existing ScreenCoach and document handling | PASSED | Screenshot, redaction, browser-tab sharing, denial, Hindi OCR, scanned document, routing and diagnostics. The first browser-tab run timed out on a near-identical fixture. The rerun passed after the fixture was visibly changed and the expected pixel change was verified. Product capture guards remained active. Final cases (local run evidence) · Initial log (local run evidence) |
| Existing MeetingFlow approval and speech | PASSED | The established Chromium scenario transcribed the existing English fixture with explicit and automatic language settings. It exercised meeting approval and transcript revision boundaries with external browser requests blocked. Browser speech records (local run evidence) |
| Responsive shell and keyboard | PASSED | All 117 final route and viewport checks, four routes at 200% CSS zoom, keyboard palette focus restoration, and local-only Swagger rendering. Native toolbar zoom and manual assistive-technology review remain pending. Viewport sweep (local run evidence) |
| Edge and Brave smoke | PASSED | Seven routes at desktop and mobile widths in each installed browser, with no external HTTP or page errors. The compatibility checks covered navigation and layout. Smoke results (local run evidence) |
| Public data | PASSED | One pull request and patch, one issue with two comments, and matching cached reads. Chromium displayed the cached issue with non-loopback requests blocked. A simulated upstream timeout in a separate test preserved a repository-scoped cache. The first live issue origin lacked supported source files. Public fixture results (local run evidence) |
| Intelligence evaluation | PASSED | Hybrid intent 33/34 and raw local Qwen 17/34 on provisional synthetic labels. OCR exact 9/10 normal and 8/10 low contrast. [Evaluation](docs/feasibility/PART_09_EVALUATION.md) |
| Local URLs | PASSED | 21 routes and readiness endpoints returned HTTP 200. The live artifact service reported all six formats and Teach Once reported six compatible workflows. HTTP evidence (local run evidence) |
| Loopback services | PASSED | A post-test process snapshot showed Vite, FastAPI and Ollama listening on 127.0.0.1 with zero established non-loopback sockets at the snapshot time. Connection snapshot (local run evidence) |

### Zero-Cost Compliance Report

Part 09 introduced ReportLab, python-docx, python-pptx, openpyxl, lxml, XlsxWriter, et-xmlfile and charset-normalizer. Verified open-source licenses and published hashes are recorded for each wheel. No paid services, accounts, model downloads, assets or hardware were added. The optional public GitHub REST refresh uses unauthenticated reads. Local export, retrieval, speech, OCR and agent operations use only the current machine. Added expenditure and mandatory additional runtime cost are **₹0**. [Verification and resource requirements](docs/research/PART_09_RESEARCH.md)

## Part 10 — Local supervised intent routing and research exports

Overall acceptance **PARTIAL**. The trained classifier is deployed for local diagnostics and opt-in shadow comparison. Hybrid remains the default after the activation gate found no measured model-call savings. The corpus has provisional author labels, and independent human and native platform review remain open.

| Area | Status | Executed evidence |
| --- | --- | --- |
| Full automated suites | PASSED | 106 backend tests, 20 frontend tests, strict TypeScript and successful Vite build. Existing Starlette deprecation warning. Production entry 437.91 kB and VYN renderer 540.10 kB. Backend (local run evidence) · Frontend (local run evidence) · Build (local run evidence) |
| Data, trained candidates and frozen evaluation | PASSED | 207 original provisional examples, nine classes, 90 disjoint families, zero normalized duplicates or high cross-split similarities, five sparse trained candidates and one local embedding classifier. Dataset check (local run evidence) · [Benchmark](docs/feasibility/CUSTOM_ML_ROUTER_BENCHMARK.md) |
| Scored model laboratory and shadow | PASSED | Chromium checked live scores and abstention, real VYN state, the privacy-minimized correction download, denied request and a scoped document workflow. All 54 frozen hybrid decisions matched their shadow counterpart. Browser workflow (local run evidence) · Activation decision (local run evidence) |
| Trained registry degraded modes | PASSED | Three separate local Chromium instances with missing, incompatible and corrupt artifacts reported unavailable. Hybrid discovery and explicit workflow selection remained available. Degraded browser results (local run evidence) |
| Fresh write approval and retries | PASSED | Actual browser Teach Once replay used fresh context. Old approval failed and an identical retry returned the existing result. The isolated ledger recorded 0 unauthorized, 1 authorized replay, and 0 duplicate writes. Write ledger (local run evidence) |
| Research downloads | PASSED | Actual PDF, DOCX, PPTX, XLSX, Markdown and TXT reopened with matching digests and expected metrics. Both PDF pages rendered and inspected. DOCX and XLSX tables, PPTX tables and native charts in PPTX and XLSX were checked structurally. Native Office visual inspection was not run. File validation (local run evidence) |
| Chromium, Edge and Brave compatibility | PASSED | Each of the three installed browsers rendered 12 routes at desktop and mobile widths. The model lab accepted keyboard focus and reflowed at 200% CSS zoom in each browser. This was a compatibility smoke for Edge and Brave. Compatibility records (local run evidence) |
| Local services and readiness | PASSED | 23 localhost URLs returned HTTP 200. Live model inference returned actual class scores. Browser tests intercepted and blocked non-loopback HTTP. A separate process snapshot observed only loopback listeners and no established non-loopback connections for Vite, FastAPI and Ollama at sample time. URLs (local run evidence) · Live prediction (local run evidence) · Network snapshot (local run evidence) |

### Zero-Cost Compliance Report

Part 10 added five training-only packages. Verified Windows/Python wheels totaled 60,338,733 bytes. scikit-learn, NumPy, SciPy, joblib and threadpoolctl were installed offline from hash-checked wheels with license evidence retained. The deployed ACTOVYN model consists of 1,720,205 bytes of trained numerical weights. Existing pinned Qwen and embedding models, export libraries, fonts and browser tooling were reused. Additional expenditure and mandatory additional runtime cost were both **₹0**. No new accounts, cloud services, pretrained downloads, paid tools or hardware were introduced. [Dependency evidence](docs/research/PART_10_RESEARCH.md)

## Part 11 — AIR v2 and bounded planning

Overall acceptance **PARTIAL**. The local supervised model and advisory planner are integrated. The proposed assist policy remains shadow-only and the local fine-tuning preflight was blocked before provisioning.

| Area | Status | Actual verification |
| --- | --- | --- |
| Automated suites | PASSED | 111 backend tests, 20 frontend tests, strict TypeScript and Vite production build. The current Starlette deprecation and renderer-size warnings remain. Backend (local run evidence) · Frontend (local run evidence) · Production build (local run evidence) |
| AIR training and integrity | PASSED | Original v1 numerical refit matched its exact SHA-256. Five v2 candidates fitted, one released, with 63 runtime score matches. No detected split family or normalized duplicate overlap. Reproduction (local run evidence) · Leakage (local run evidence) · V2 comparison (local run evidence) |
| Operational research | PARTIAL | 48/63 hybrid versus 53/63 research-only read suggestions under grouped operational scoring, zero new observed unsupported suggestions and no end-to-end assisted product activation. Decision (local run evidence) |
| Actual local Qwen and browser Model Lab | PASSED | Both AIR versions scored live requests. Chromium displayed raw Qwen advice alongside the registered document plan when they differed. Local planner advice created no execution. The raw benchmark recorded basic 2/36 and guided 5/36 exact under 36/36 schema compliance per prompt. Browser (local run evidence) · LLM benchmark (local run evidence) |
| Actual workflow execution and approval | PASSED | Ten checks across six registered workflows. Negated publication stayed local. Publication and missing context were blocked. Four fresh approval consumptions, zero unauthorized writes, zero duplicate consumptions. Execution (local run evidence) · Ledger (local run evidence) |
| Existing native providers | PARTIAL | Two pinned local embeddings. Six English, Hindi and mixed OCR fixtures gave 2/6 exact and 4/6 identifier matches per tested profile. Retained audio fixture rerun measured WER 10.0% English and 58.3% Hindi. Native picker and natural Hinglish remain open. Provider inventory (local run evidence) · OCR (local run evidence) · Speech (local run evidence) |
| Artifact downloads | PASSED | Six browser files had matching hashes and reopened. Both PDF pages rendered. DOCX, PPTX and XLSX native structures and measured numbers were checked. Office visual render remains open. File validation (local run evidence) |
| Compatibility smoke | PASSED | Chromium, Edge and Brave opened the updated Model Lab, Action Agent, Artifact Studio and ScreenCoach at desktop and mobile widths. Scope covered layout and navigation. Browser smoke (local run evidence) |
| Local readiness | PASSED | 24 loopback URLs returned HTTP 200 and the live v2 diagnostic returned actual scores. Chromium flow blocked non-loopback HTTP. Verified URLs (local run evidence) · Model evidence (local run evidence) |

### Zero-Cost Compliance Report

Part 11 introduced locally fitted AIR v2 numerical weights and original synthetic data. It reused the existing open-source Python training stack, pinned local Ollama models, native speech and OCR, Office/PDF libraries and browser tools. New external software, models, assets, services and hardware all total zero additions. No large checkpoint or training runtime was acquired. Additional expenditure and mandatory additional runtime expenditure were **₹0**. [Research and cost evidence](docs/research/PART_11_RESEARCH.md)

## Part 12

Backend 116 passed. Frontend 21 passed. TypeScript and Vite production build passed. Chromium completed 60 width checks and two additional browsers completed layout smoke. Ten isolated Action Agent scenarios covered six workflows. All six research exports passed parser checks. See the [acceptance record](docs/development/RELEASE_CANDIDATE_ACCEPTANCE.md) for scope and unresolved checks.

## Part 13

Backend 120 passed. Frontend 21 passed. TypeScript and Vite build passed. Production Chromium covered 60 viewport checks, keyboard navigation, workflow replay, model outline, artifacts and native OCR and speech with synthetic inputs. Recovery verified original digests in SQLite backup and restored a saved revision and PDF. [Release evidence](docs/final/ACCEPTANCE.md)

## Part 14 publication regression

A fresh Windows virtual environment and npm install used the locked manifests. The clean core backend run reported 117 passes and three optional native OCR skips before the Part 14 tests were added. The final candidate used the verified existing OCR provider and reported 123 passes. Frontend units reported 21 passes, and strict TypeScript and the production build passed. See the [publication checkpoint](docs/development/PART_14_PROGRESS.md).

## Part 15 demo regressions

124 backend tests and 21 frontend tests passed. Strict TypeScript and the Vite production build passed. The isolated production recording exercised the local AI, approved write, evidence, and export paths. The demo API test covered missing assets, fixed media names and byte ranges. The final H.264 and AAC masters decoded successfully, with no black intervals of at least half a second. Both English sidecar formats have identical cue intervals. [Media validation](docs/development/PART_15_VIDEO_VALIDATION.json)

## Part 16 final regression

128 backend tests and 21 frontend tests passed. Strict TypeScript and the Vite production build passed in the canonical checkout. An independent fresh checkout on the same Windows machine installed the pinned core packages and built the production frontend. The canonical startup, repeated start, independent demo restart, occupied port protection, and missing-prerequisite errors were exercised.

An isolated browser exercised the dispatch workflow from indexing and source inspection through Whisper transcription, a confirmed local issue draft, independent SQLite read-back, a verified PDF, and fresh template replay. Seven input formats were indexed and six export formats reopened with their parsers. The restored production service read back three synthetic originals. Player playback, its missing-media behavior, 320 CSS-pixel reflow on six pages, keyboard search and VYN guidance passed targeted browser checks. Native Windows permissions, toolbar zoom, Narrator, Office layout and independent labels remain open. [Part 16 checkpoints and acceptance matrix](docs/development/PART_16_PROGRESS.md)
