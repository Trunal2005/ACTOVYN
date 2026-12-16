# Part 06B workflow engine

Action Agent uses the same local execution store for legacy single-draft runs and version 2 workflow plans. A typed context selects the source collection, transcript version, immutable repository snapshot, or document evidence as required. Direct mode uses the selected workflow without a planning model call. Model mode classifies the instruction with pinned local Qwen and checks that the intent agrees with the selected context. The plan's tools and write permissions are assigned by the server.

| Workflow | Behavior |
| --- | --- |
| Meeting issue draft | Resolve an approved task and exact or uniquely ranked repository source. Show the exact draft before authorizing the local write. |
| Batch meeting drafts | Select up to five approved tasks and preview their individual drafts and source references. Confirm an explicit subset. |
| Document evidence brief | Inspect up to three passages per selected document. Show scope, limits, and conflicting simple labeled values in the cited text. |
| Repository impact | Resolve a file or symbol in one immutable snapshot. Trace direct and reverse-transitive static import relationships with actual declaration lines. |
| Supported memory | Confirm a literal document-backed finding. Check for duplicate and related memories. Save and verify a fact with its document origin. |
| Project brief | Combine explicitly selected document passages, eligible meeting evidence, and source-backed repository relationships. Keep each provenance type identifiable. |

An approved write runs in the existing SQLite transaction with the exact payload hash, plan revision and selected context. Batch writes are atomic for the selected subset. A stale or invalid item aborts the selected batch. New task, transcript, source, or draft state requires a fresh preview. Matching duplicate confirmation returns the existing result. Verification reads each stored record after commit. An interrupted run retains any committed result and never automatically replays a write.

Ambiguous symbols display candidate locations and source excerpts before a run starts. An exact file or qualified symbol identifies one location. Implicit matches are only candidates for explicit human approval. Missing evidence is reported as partial. Static imports indicate possible impact. Document summaries cover retrieved passages only.

Smart AI Engine shows the pinned provider state, live agent workload, registered tools and actual recent route timing. The probe uses the existing loopback inventory request. Direct workflows remain available with the model unavailable. Restart behavior and VYN's sequence-based activity polling reuse the existing engine.

## Local verification

Start the existing Ollama, backend and frontend services with `pwsh -File scripts/dev/start.ps1 -Service <service>`. Run the backend suite from `backend` with `.venv/Scripts/python.exe -m pytest`, the frontend checks with `npm --prefix frontend run test` and `npm --prefix frontend run build`, and the synthetic browser workflow with `python frontend/tests/part_06b_browser.py`.
