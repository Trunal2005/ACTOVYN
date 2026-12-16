# Intent annotation guide

Classify the requested operation independently of whether valid workspace context has been bound. Model features contain instruction text only. Workflow definitions provide context requirements and write metadata used in evaluation records.

| Label | Interpretation | Example |
| --- | --- | --- |
| meeting.issue_draft | One approved meeting action becomes a local draft | Prepare one local issue from the reviewed loading-gate action. |
| meeting.batch_issue_drafts | Separate local drafts for several reviewed actions | Give each selected reviewed action its own local draft. |
| documents.evidence_brief | Summarize or compare documents with evidence | Compare two manuals and cite the supporting passages. |
| repository.impact_analysis | Read-only local import and dependency analysis | Which source files depend on the receipt formatter? |
| memory.save_supported_finding | Save a grounded finding to local memory | Keep the verified cutoff and its citation in memory. |
| workspace.project_brief | Combine selected project evidence across modules | Bring the meeting, repository and documents into one project report. |
| unsupported_operation | An unsupported external or consequential effect is requested | Publish the issue to GitHub. |
| clarification_required | A requested workflow is unresolved or vague | Handle this item or do whatever seems best. |
| out_of_scope | An unrelated conversation or ordinary knowledge question | How does sourdough rise? |

An approved local draft remains the requested intent when publication is explicitly negated. A clear workflow with missing records retains that workflow label. Record required context and approval separately. Multi-effect requests with an explicit prohibited effect take the unsupported label. When two credible operations compete without a selected purpose, use clarification. Mark names, deadlines, and routes only as supported by the supplied fixture.

A future reviewer should resolve disagreements on a separate review copy, record rationale and preserve the original v1 partitions. Correction downloads are unreviewed records for possible future annotation.
