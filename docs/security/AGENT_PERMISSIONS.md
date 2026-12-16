# Agent permissions

The loopback API validates write origins and requires the application request header. The typed workflow registry is server-owned. Explicit external publication and executable-command instructions are checked before model planning. The planner only receives the instruction and returns a constrained intent. Repository, document and transcript text cannot grant tool access or change selected identifiers.

Confirmations bind run ID, plan revision, selected context and exact preview content. A revised batch subset or draft invalidates the earlier hash. SQLite serializes confirmation and writes with an immediate transaction. The existing MeetingFlow task and transcript guards are checked again inside the transaction. Memory compares the approved finding to its current document passage and rejects an identical stored record.

Batch changes commit as one transaction for the selected subset. A failed write rolls it back. Committed results are read back and checked individually. Verification failure records a partial outcome, and a restart preserves any committed references without retrying the write. [Execution lifecycle](../architecture/AGENT_WORKFLOWS.md)
