# Teach Once architecture

A template starts from a completed Action Agent run with a validated plan. It persists the workflow ID, version, contract fingerprint and author-facing metadata in immutable revisions. The registry specifies required and optional binding fields and permitted tools.

Replay requires a selected revision and fresh bindings. The normal Action Agent execution path handles validation, plan, progress and verification. The run and idempotency record are committed in one storage transaction. A reused request ID with a different payload fails. Consequential local writes pause for explicit approval of the replay's payload. Approval and context from the source run are absent from the template.

History, compare, restore, duplicate and replay are available from the library. Older browser instruction drafts remain visible for reference and can be converted by completing an actual supported workflow. Templates are contract-bound and can become incompatible when a registry contract changes.
