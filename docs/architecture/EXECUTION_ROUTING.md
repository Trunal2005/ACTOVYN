# Execution routing

Direct mode creates a typed plan for an explicitly selected workflow. Model mode uses the existing loopback Qwen adapter with a schema-constrained intent. A model result must agree with the selected context before any workflow tool runs. Missing scope and unsupported or unclear intent produce a terminal result with the relevant error.

Plans have three read steps and at most two additional write and verification steps. Active work is limited to one agent workload. The classifier gets a 70-second budget and one retry for malformed output. Tools use bounded document scopes, five-task batches and a five-second execution budget. Human approval waits are recorded separately. Read-only workflows can run while previews are pending.

Polling replays persisted event sequences and refreshes the same run after a browser reload. Cancellation prevents a pending write or subsequent tool. Restart marks in-progress runs interrupted and keeps any committed result reference. Start a new run with refreshed context before retrying a failed write. [Permissions](../security/AGENT_PERMISSIONS.md)
