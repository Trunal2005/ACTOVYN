# Part 01 architecture

The browser uses React, React Router, strict TypeScript, and Vite. The marketing landing page and workspace are separate routed features. The shared VYN overlay remains mounted between routes. Non-sensitive motion and VYN preferences use localStorage.

VYN separates state transitions, spatial math, movement, guide metadata, and presentation. Pointer capture handles drag interactions. Bounded Web Animations keyframes handle travel, and reduced-motion mode uses immediate positioning. VYN’s future agent event union is a contract only.

Part 01B adds separate translation, facing, lift, posture, pose, and shadow layers. The VYN controller manages the behavior clock with one pending phase deadline. It defers travel when the document is hidden, an input is active, a panel or modal needs attention, or every sampled curve intersects reserved controls. Pointer capture starts from the rendered travel position. Manual movement and guidance override automatic travel. CSS owns the in-place motion, and one bounded Web Animations sequence owns each trip.

The workspace can store a command draft with its context in this browser. The composer displays execution as planned. Its local inspector uses the same backend status hooks as Settings. The landing horizon is static CSS.

Vite proxies same-origin API requests to FastAPI on IPv4 loopback. The client checks backend availability before querying system and Ollama status. An isolated, timeout-bounded Ollama probe bypasses proxies, accepts no redirects, and never requests inference. FastAPI serves typed health, system, runtime and capability contracts and offline OpenAPI documentation.

No database or AI engine is required in this part.

## Part 02

React still owns routes, interaction and bounded viewport travel. Three.js owns procedural geometry, joint pose blending and WebGL resources. The landing hero and workspace companion each acquire a renderer only on their active route. See [the VYN rig and quality modes](./docs/design/VYN_3D.md).

The command interface uses same-origin FastAPI routes. FastAPI validates a versioned request, checks the installed model against a pinned tag and digest, then runs at most one asynchronous local job at a time. The job service uses the dedicated cloud-disabled Ollama address `127.0.0.1:11435`. It ignores proxies and rejects redirects. Clients poll for typed status and can cancel an active run. Run records are bounded and expire in memory. The browser can clear the latest saved response.

Text completions are rendered as plain text. Pydantic validates extraction structure and tool arguments. Extraction evidence must match the supplied text and unsupported owners or deadlines are cleared. The tool registry provides local date, word counts and text statistics only. The same run state drives VYN's real inference and completion gestures.

## Part 03

Part 03 adds a private SQLite knowledge store, bounded extraction worker, scoped keyword and semantic retrieval, and a validated evidence API. The same cloud-disabled Ollama runtime handles both models, and VYN follows actual indexing and question activity. See the [knowledge architecture](docs/architecture/KNOWLEDGE_ARCHITECTURE.md) and [evidence contract](docs/architecture/EVIDENCE_CONTRACT.md).

## Part 04

See [repository snapshots](docs/architecture/REPOSITORY_INTELLIGENCE.md), [architecture graphs](docs/architecture/ARCHITECTURE_GRAPH.md), and [retrieval routing](docs/architecture/RETRIEVAL_ROUTING.md).

## Part 05

See [MeetingFlow architecture](docs/architecture/MEETINGFLOW_ARCHITECTURE.md), [speech provider](docs/architecture/SPEECH_PROVIDER.md), and [audio privacy](docs/security/AUDIO_AND_MEETING_PRIVACY.md).

## Part 06A

Action Agent uses local Qwen intent classification and a fixed five-step workflow across approved meeting tasks, immutable code snapshots, and local issue drafts. SQLite holds run history, approval decisions, and ordered events. The local write and confirmation consumption share a transaction. A separate read-back determines completion. [Agent engine](docs/architecture/AGENT_ENGINE.md)

## Part 06B

Version 2 plans share the existing run store and add explicit workflow selection, source-specific typed contexts, read-only evidence reports, atomic draft batches and approved memory. Smart AI Engine displays loopback model inventory and actual run metrics. [Agent workflows](docs/architecture/AGENT_WORKFLOWS.md)

## Part 07A

ScreenCoach uses manual browser capture and a shared local OCR provider. Frame evidence and guidance remain temporary. Document Intelligence invokes the same provider through the existing disposable PDF extraction process and keeps OCR page provenance in the local index. Capability-aware routing checks requested effects and suggests explicitly scoped context before an agent run. [ScreenCoach](docs/architecture/SCREENCOACH_ARCHITECTURE.md) · [OCR provider](docs/architecture/OCR_PROVIDER.md)
## Part 07B reliability

The Action Agent advisory endpoint layers deterministic effect checks, multilingual lexical matching, optional local embedding and read-only Qwen assessment. The advisory result has no approval or tool execution authority. The existing typed tool registry validates selected workspace records at planning and execution.

ScreenCoach receives one manual screenshot or captured frame per OCR operation. Browser-local sampling invalidates materially changed frames. The backend independently rejects expired or replaced live frame IDs and model-selected regions outside the current candidate set. Typed diagnostics expose measured activity without payload content.

Document extraction preserves embedded PDF text where present. The bounded native OCR path can recognize scanned pages, attempt right-angle rotation when confidence is low, and record page outcomes in SQLite schema 9. Sources and page reports share collection scope and deletion lifecycle. Extractive answer validation rechecks the stored citation against its current source revision.

## Part 08

The workspace shell lazy-loads Knowledge, Repository Intelligence and MeetingFlow. Native dialog focus controls support the keyboard palette. Teach Once and Artifact Studio keep explicitly saved browser-local drafts in bounded libraries separate from the server-side knowledge database. Teach Once hands natural-language instructions to Action Agent.

Repository comparison reads only source digests and text in two validated snapshots of the selected repository. The provider-metrics mapper uses Ollama's nanosecond fields and keeps unavailable values null. Scanned PDFs use the single luminance-conditioned pass before the existing rotation checks.


## Part 09

SQLite schema v10 adds artifact revision and verified export storage, versioned workflow templates and replay request IDs, scoped Git commit caches, and optional public metadata detail caches. Artifact Studio and Teach Once share the existing private store and Action Agent execution gate. Repository history is available from an explicitly selected Git bundle.

[Artifact Studio](docs/architecture/ARTIFACT_STUDIO.md) · [Teach Once](docs/architecture/TEACH_ONCE.md) · [Repository history](docs/architecture/REPOSITORY_HISTORY.md)

## Part 10

Local supervised intent diagnostics use a bounded, checksummed numerical registry. Shadow scores stay advisory and the hybrid route remains the default. Model Laboratory queries actual local inference and registry evaluation records. Artifact Studio can render measured research and preserve the registered provenance across revisions.

[Intent router](docs/architecture/ML_ROUTER.md) · [Registry](docs/architecture/MODEL_REGISTRY.md)

## Part 11

AIR v1 and v2 use independent checksummed release files and explicit Model Lab and shadow selectors. The v2 dataset reuses originals from the v1 training partition. Its expansion, calibration, and frozen test results are tracked separately. The advisory planner preserves the existing registry and separates raw Qwen intent from proposed context and steps.

[Planner architecture](docs/architecture/AGENTIC_PLANNER.md) · [AIR v2 benchmark](docs/feasibility/AIR_V2_BENCHMARK.md)

## Part 12 guarded read mode

Planner previews verify any supplied scope and use server-owned registered workflow steps. The optional model can suggest a label from the eligible set. Action Agent's dedicated assisted endpoints require an explicit read-only workflow and verified source scope, then reuse standard run validation and evidence checks. The saved run records the route choice. Hybrid remains the default.

## Part 13 production and recovery

Experimental assisted reads preserve a permitted and validated hybrid result. AIR v2 is consulted only for an eligible unresolved read. Assisted validation errors describe missing inputs, mismatched scope, clarification or a prohibited effect without changing HTTP semantics.

The production runner serves built routes, local assets and the API from one loopback FastAPI process. PowerShell records listener ownership and requests graceful Uvicorn shutdown through an instance-specific file. Recovery copies a consistent SQLite snapshot while holding the application's write lock and copies the matching managed document blobs. Integrity, foreign keys and source digests must pass before the recovery receipt is published.

## Part 14 publication portability

Production sets the local write-origin allowlist from its configured loopback port. The compiled UI, vendored API documentation and runtime fonts remain same-origin. Shipped aggregate research is available on a fresh checkout. Operational data and generated test evidence stay outside source control.

[Publication checkpoint](docs/development/PART_14_PROGRESS.md)
