# Workflow registry

The version 2 registry in `backend/app/agent_workflows.py` declares fields and permitted sequence for each workflow. The route diagnostics endpoint describes required and optional context, readiness, approval requirements and actual tool identifiers.

| Workflow | Required context |
| --- | --- |
| Meeting issue draft | Collection, meeting, transcript version, approved task, repository and snapshot |
| Batch meeting drafts | Same meeting and repository scope, with up to five selected tasks |
| Document evidence brief | Collection and up to twelve selected documents |
| Repository impact analysis | Repository, snapshot and exact file or symbol |
| Save supported memory | Collection, document passage and memory title |
| Cross-module project brief | Collection, documents, current meeting and transcript version, repository and snapshot |

The same approved task lookup and local draft service power both meeting workflows. The remaining tools check document scope, select passages, walk stored import edges, verify citations, and preview or persist an exact memory record. Tools cannot take executable commands or external destinations. [Workflow behavior](AGENT_WORKFLOWS.md)
