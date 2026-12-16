# Local Action Agent

Part 06B extends the engine below with version 2 plans, document and repository reports, batch drafts, and supported memory. Legacy single-draft records retain their original schema. [Current workflows](AGENT_WORKFLOWS.md) · [Workflow registry](WORKFLOW_REGISTRY.md) · [Execution routing](EXECUTION_ROUTING.md)

Action Agent supports one intent. It prepares a local issue draft from a selected, approved MeetingFlow action and related code in a selected immutable repository snapshot. Workspace's Agent mode opens the same composer with the instruction filled in. The user's explicit choices bind the context.

## Planning and execution

The pinned CPU Qwen3 model classifies the user's instruction as local draft, unsupported, or clarification required. The planner can retry malformed JSON once. It receives no repository contents, transcript, credentials, or tools. The application binds identifiers, builds a typed plan of five steps, and validates their exact ordering, arguments and outputs.

| Tool | Behavior |
| --- | --- |
| `meeting.get_approved_task` | Checks collection, current transcript, review and action approval, then validates its stored quotation. |
| `repository.lookup_source` | Resolves an exact file or symbol when supplied. Otherwise, it requires one best match with at least two overlapping words in the task text and indexed names. Returns the stored file digest and source location. |
| `draft.prepare` | Builds a local preview with the exact title, body, operation and evidence. Missing or ambiguous source ends the run with a partial result. |
| `draft.save` | Rechecks task revision, transcript, existing draft and snapshot. Uses the MeetingFlow persistence function to save only the confirmed payload. |
| `draft.verify` | Reads the draft by its action identifier and verifies its meeting, transcript, title, body and source association. |

The repository's snapshot is its own indexed collection. Its identifier is verified against the selected repository. Meeting reads separately use the explicit knowledge collection. Imported text is displayed as text, and its contents cannot authorize tools. The only agent write modifies the local draft associated with the current approved task. Browser writes require ACTOVYN's loopback origin checks and a custom request header. The app is a single-user local workspace.

## State and approval

The backend records created, planning, validating, running, awaiting approval, executing, verifying, and completed states along with terminal failure, partial, rejection, cancellation and interruption. Waiting for a decision releases the active workload slot. The event endpoint returns actual state and step events with ordered sequence numbers. React polls by sequence and restores a run from its URL. VYN uses backend activity.

The plan, revision, context, exact preview and target are bound by a per-run hash. Editing a pending preview produces a new revision and hash. Confirming writes the decision server-side. The write transaction consumes that confirmation, persists the draft and records its result together. An identical confirmation can return the current or final run state without writing again. Verification happens in a fresh read after commit. If it fails, the run shows a partial result with the recorded draft identifier.

Cancellation stops planning or later read steps and closes pending confirmation. Once a confirmed write begins, the write transaction is allowed to settle. After restart, the database marks unfinished runs interrupted and closes pending confirmation. Recorded results remain inspectable. Recovery never replays a write.

The backend admits one active agent workload and up to eight pending previews. Planning uses the existing model slot and a 70-second deadline. Each database tool has a five-second execution budget and uses the existing bounded snapshot data. The human approval interval is recorded separately. Run and event logs contain operational metadata and the user instruction and preview, without duplicating the full transcript or file contents.

## Run locally

From the repository root, launch the existing services in separate terminals with `pwsh -File scripts/dev/start.ps1 -Service ollama`, `-Service backend` and `-Service frontend`. Use the [Action Agent](http://localhost:5173/workspace/action-agent) and [readiness endpoint](http://127.0.0.1:8000/api/v1/agent/status). Run `python frontend/tests/part_06a_browser.py` against those services for the synthetic smoke test.
