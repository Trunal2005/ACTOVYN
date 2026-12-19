# ACTOVYN Project Dissertation - Release Candidate

## Project identity and scope

ACTOVYN is a Windows-first local AI workspace for selected documents, meetings, code and screen evidence. Student name: \[Enter name\]. Institution: \[Enter institution\]. Faculty guide: \[Enter name\]. Academic year: \[Enter year\].

## System architecture

A loopback FastAPI service exposes the built React frontend. SQLite persists collection-scoped evidence, job records and workflow revisions; local providers perform optional inference. Source: ARCHITECTURE.md.

## Knowledge architecture

Documents are original local files. Extraction creates manageable source-version chunks, FTS5 ranks terms, and the optional pinned local embedding provider provides semantic scores. Evidence IDs and hashes bind the persisted text.

The browser sends bounded document uploads to FastAPI. A single durable worker extracts text in a time- and memory-bounded subprocess, preserves source coordinates, chunks the result, commits searchable text, and attempts local embeddings. Text is searchable while vectors are built. FastAPI enforces the selected collection and optional source IDs before ranking and again when reading evidence. VYN watches the live worker and question states through `/api/v1/knowledge/activity`.

Uploads are capped at 25 MiB each. The browser accepts ten files per batch. Document limits include 300 PDF pages, 5,000 rows, 60,000 cells, 350,000 extracted characters and 320 chunks. Partial and failed processing are visible in the library. The semantic candidate scan is bounded to 4,000 vectors per query. The context sent to the generator is bounded to five chunks, 32 selectable spans and approximately 3,000 UTF-8 bytes of evidence. Narrow the collection or choose individual sources for large libraries.

The default directory is `data/knowledge` outside the frontend asset tree. `ACTOVYN_KNOWLEDGE_DIR` can point to a separate private location. `knowledge.sqlite3` uses foreign keys, WAL and bounded busy waits. Schema version 1 creates collections, sources, chunks, vectors, jobs, query diagnostics, file cleanup tracking and optional FTS5 triggers. Version 2 adds durable job stage timings. Version 3 adds PDF page counts, populated during indexing. Startup resumes queued jobs, marks interrupted jobs as retryable failures and reconciles abandoned private files. Upload filenames are metadata. Originals are stored under generated IDs, SHA-256 detects duplicates within a collection, and replacement versions keep distinct source identities.

User-authored notes and explicitly approved facts are indexed through the same worker and can reference a document in their own collection. They support edit and delete. General chat does not automatically write to memory. Deleting a source removes associated keyword entries, vectors and evidence; original file removal is retried if interrupted. Source replacement keeps historical evidence inspectable until the corresponding version is deleted.

For a portable backup, stop the ACTOVYN backend and copy the entire knowledge directory to a private location. For an online backup, use a SQLite-consistent database backup plus coordinated original-file storage. Keep copies local and restore into a stopped backend.

FTS5 BM25 provides lexical ranking, with term overlap as the fallback when FTS5 is unavailable. Dense search scans collection-local normalized 1,024-dimension float32 vectors using cosine similarity. Stored vectors include their model identity and digest. Hybrid search combines ranked lists through reciprocal rank fusion with k=60. Embedding fallback is visible in the response and readiness. Reindex a partial document after the embedding provider becomes available.

See the \[evidence contract\](EVIDENCE_CONTRACT.md) and \[document security notes\](../security/DOCUMENT_SECURITY.md).

Source: docs/architecture/KNOWLEDGE_ARCHITECTURE.md

## OCR reliability

A synthetic concurrent probe reproduced one immediate busy failure among two simultaneous attempts. The bounded cross-process lock wait, typed page outcomes and existing reindex action improve recovery. Three isolated and two concurrent post-change probes succeeded.

## Scanned PDF evidence

The historical Normandy country answer refusal corresponded to separate OCR lines containing Normandy and France. The revised alignment-aware chunking preserves line boxes and confidence; live answer validation remains a separate gate.

## Action Agent and approval

Registered workflows use validated context. A plan revision and exact write payload are bound to approval; persisted read-back verifies execution. The production hybrid router retains authority.

Part 06B extends the engine below with version 2 plans, document and repository reports, batch drafts, and supported memory. Legacy single-draft records retain their original schema. \[Current workflows\](AGENT_WORKFLOWS.md) · \[Workflow registry\](WORKFLOW_REGISTRY.md) · \[Execution routing\](EXECUTION_ROUTING.md)

Action Agent supports one intent. It prepares a local issue draft from a selected, approved MeetingFlow action and related code in a selected immutable repository snapshot. Workspace's Agent mode opens the same composer with the instruction filled in. The user's explicit choices bind the context.

The pinned CPU Qwen3 model classifies the user's instruction as local draft, unsupported, or clarification required. The planner can retry malformed JSON once. It receives no repository contents, transcript, credentials, or tools. The application binds identifiers, builds a typed plan of five steps, and validates their exact ordering, arguments and outputs.

The repository's snapshot is its own indexed collection. Its identifier is verified against the selected repository. Meeting reads separately use the explicit knowledge collection. Imported text is displayed as text, and its contents cannot authorize tools. The only agent write modifies the local draft associated with the current approved task. Browser writes require ACTOVYN's loopback origin checks and a custom request header. The app is a single-user local workspace.

The backend records created, planning, validating, running, awaiting approval, executing, verifying, and completed states along with terminal failure, partial, rejection, cancellation and interruption. Waiting for a decision releases the active workload slot. The event endpoint returns actual state and step events with ordered sequence numbers. React polls by sequence and restores a run from its URL. VYN uses backend activity.

The plan, revision, context, exact preview and target are bound by a per-run hash. Editing a pending preview produces a new revision and hash. Confirming writes the decision server-side. The write transaction consumes that confirmation, persists the draft and records its result together. An identical confirmation can return the current or final run state without writing again. Verification happens in a fresh read after commit. If it fails, the run shows a partial result with the recorded draft identifier.

Cancellation stops planning or later read steps and closes pending confirmation. Once a confirmed write begins, the write transaction is allowed to settle. After restart, the database marks unfinished runs interrupted and closes pending confirmation. Recorded results remain inspectable. Recovery never replays a write.

The backend admits one active agent workload and up to eight pending previews. Planning uses the existing model slot and a 70-second deadline. Each database tool has a five-second execution budget and uses the existing bounded snapshot data. The human approval interval is recorded separately. Run and event logs contain operational metadata and the user instruction and preview, without duplicating the full transcript or file contents.

Source: docs/architecture/AGENT_ENGINE.md

## MeetingFlow

Local Whisper and optional Silero VAD convert uploaded or recorded audio. Transcript versions retain review and evidence provenance. Findings can be drafted only after explicit review.

The loopback service accepts a browser-normalized recording or a reference transcript. One meeting operation at a time coordinates local ASR, Qwen analysis and explicit transcript embedding batches. Native speech shares the local model concurrency gate. VYN reads actual operation states from the existing activity endpoint.

Schema version 6 adds meetings, transcript versions and reviewed findings. The private SQLite database stores normalized WAV recordings and transcript revisions. Each revision receives an ordinary scoped knowledge source. Only the current transcript participates in ordinary search. Historical evidence remains inspectable. A correction starts a new version and requires explicit re-analysis. MeetingFlow presents an extractive overview from classified findings. Older analysis and user reviews are attached to their original versions.

Intelligent Memory lists current transcripts and uses existing keyword search. A bounded explicit embedding action indexes up to 24 transcript passages for semantic and hybrid search. Workspace meeting context scopes questions to a selected meeting. Approved task reviews can link an existing repository file or symbol from a selected snapshot and create an editable local draft. Existing cached issue titles can be included as possible related issues. There are no external writes.

Source: docs/architecture/MEETINGFLOW_ARCHITECTURE.md

## ScreenCoach

User-initiated frames are cropped and redacted prior to local OCR. Temporary frame evidence is scoped to the current frame. Stop, clear and navigation release owned capture resources.

ScreenCoach accepts user-selected PNG, JPEG and WebP screenshots, pasted images, or a frame copied manually from a browser-selected shared source. The browser runs crop and solid redaction on the pixel buffer before submission. Upload and sharing require explicit actions. The app checks the current sharing track and compares encoded frame hashes to avoid replacing an unchanged manual capture.

The API holds one OCR result per short-lived session. Each new frame gets an opaque identifier. Guidance requests include that identifier. The pinned local Qwen model selects evidence IDs from relevant OCR lines. A deterministic explanation uses the verified region text. Screenshot processing and guidance publish activity through the existing workspace feed.

Client navigation stops owned tracks and clears session evidence. The backend expiry timer releases abandoned results. Screen evidence is temporary. Scanned document evidence is retained only through the user's Document Intelligence import. \[Evidence\](SCREEN_EVIDENCE.md) · \[Privacy\](../security/SCREEN_PRIVACY.md)

Source: docs/architecture/SCREENCOACH_ARCHITECTURE.md

## Repositories and architecture

Repository snapshots and local bundles remain scoped and untrusted. Static Python and JavaScript/TypeScript relationships, code evidence and Git history support impact analysis.

GitHub Intelligence accepts an explicitly selected local directory or a public GitHub repository URL. Local imports use the directory picker and capture eligible working-tree text. A local Git working tree is treated like a source folder. Local commit history remains unavailable. Public imports pin a commit, validate each accepted blob against its tree identity and persist its text locally.

Schema versions 4–5 add repository identities, snapshots, copied source and cached public activity. Each snapshot has its own internal collection, chunk IDs, FTS and optional vectors. A transaction publishes the snapshot only after source and index inserts succeed. Selecting historical snapshots preserves their stored evidence. Refresh deduplicates identical manifests and otherwise rebuilds a fresh snapshot. Deletion cascades through managed data and leaves the original directory intact.

Imports cap individual files at 96 KiB and the submitted UTF-8 corpus at 4 MiB. The browser considers at most 180 source files. Public source import caps at 24 eligible files and reports partial trees. Python supports AST symbols and static imports on Python 3.13. JavaScript, TypeScript, Markdown, configuration and CSS are searchable as text. Exact symbol lookup takes the direct route. Other searches reuse scoped keyword, semantic and hybrid retrieval. An explicit embedding operation indexes up to 24 passages per call with the existing local model.

GitHub activity synchronization is a separate user action. It caches bounded recent commit, pull request and issue summaries. Similarity matches overlapping terms in cached issue titles. The initial release does not include detailed diffs, review threads, pagination across complete history, private GitHub access, or embeddings for issues.

Source: docs/architecture/REPOSITORY_INTELLIGENCE.md

## Artifact Studio

Validated revisions export PDF, DOCX, PPTX, XLSX, Markdown and text. User-supplied spreadsheet strings remain inert. The local preview is not native Office rendering.

Artifacts live in ACTOVYN’s private SQLite knowledge store with an explicit collection key. Each save appends structured content and a provenance snapshot. Restoring a revision appends another revision. Stale edits fail the expected-revision check. Existing browser drafts can be imported explicitly and deduplicated.

A draft can start from manual input, selected persisted evidence or a compatible completed Agent result. Local Qwen can suggest an outline and select from supplied evidence IDs. The server verifies citations against current persisted excerpts and saves cited revision information. The model receipt marks the generation route and confers no write authority.

Export reads a saved revision and persists its verified file bytes and digest together. PDF uses ReportLab, local Inter and the existing PDF parser and rasterizer. DOCX and PPTX use editable Office structures. XLSX preserves editable values and stores formula-like input as text. Markdown and plain text use UTF-8. File-size and content limits apply. The browser offers a structured preview for all content and a rendered PDF page preview. Advanced charts, sophisticated Office layouts and PDF complex-script shaping remain limited.

Source: docs/architecture/ARTIFACT_STUDIO.md

## Teach Once and Memory

Saved workflow templates replay the registered workflow with fresh context bindings and approval. Memory is scoped, searchable persisted evidence and notes.

A template starts from a completed Action Agent run with a validated plan. It persists the workflow ID, version, contract fingerprint and author-facing metadata in immutable revisions. The registry specifies required and optional binding fields and permitted tools.

Replay requires a selected revision and fresh bindings. The normal Action Agent execution path handles validation, plan, progress and verification. The run and idempotency record are committed in one storage transaction. A reused request ID with a different payload fails. Consequential local writes pause for explicit approval of the replay's payload. Approval and context from the source run are absent from the template.

History, compare, restore, duplicate and replay are available from the library. Older browser instruction drafts remain visible for reference and can be converted by completing an actual supported workflow. Templates are contract-bound and can become incompatible when a registry contract changes.

Source: docs/architecture/TEACH_ONCE.md

## AIR v1 and AIR v2

AIR v1 uses character n-gram TF-IDF logistic regression, 50/54 frozen test examples, macro F1 .924. AIR v2 uses word TF-IDF multinomial naive Bayes, 57/63 and macro F1 .901. Independent labels remain unavailable.

## Part 18 neural policy

The 566-parameter learned evidence policy matched a linear model on 54/54 held-out synthetic states. Stress testing achieved 5/8 after threshold; research only.

## Part 18 language adapter

SmolLM2 rank-4 LoRA changed 30,720 adapter parameters in 84 local updates; 30/36 outputs were valid JSON but 0/36 complete exact proposals. The result did not meet planner activation.

## Part 19 experiments

The 133-parameter ranker tied other rankers on 60/60 matched synthetic scoped reads. Fine-tuned spaced SmolLM2 reached 11/160 raw and 18/160 constrained exact proposals, below its activation threshold.

## Part 20 AVE

The 307-parameter support classifier reached 70/80 scoped tasks; improved deterministic verification reached 80/80 compared with the previous 40/80. AVE remains research-only.

## External local providers

Pinned Qwen generative and embedding models are externally pretrained. Whisper, Silero VAD and Tesseract are externally developed. No local foundation-model training occurred. Licensing and local provisioning remain documented.

## VYN and accessibility

VYN is an original articulated procedural Three.js character. Actual command and tool activity determines visual states. Reduced motion, static illustration, visibility pause and renderer disposal support resource-conscious interaction.

## Release acceptance and research limitations

The project remains a release candidate. Zero independent reviewers have participated. Physical microphone, native picker, native browser zoom, Narrator and external usability remain outstanding.

## Reproduction and sources

Use the project README and verified local launcher, official architecture documents in docs/architecture, model inventory and research receipts in ml, Part 21 and Part 23 progress reports, and the blinded independent review instructions. No additional costs or services are required.
