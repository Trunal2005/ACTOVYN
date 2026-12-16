# Part 09 control inventory

| Surface | Controls exercised or traced | Evidence |
| --- | --- | --- |
| Workspace | Navigation to each module, save and reload existing drafts, archive, snapshot compare | Baseline Chromium |
| Artifact Studio | Collection, open from Agent, edit, add block, evidence search, save, history, restore, format selection, download, PDF preview | Chromium covered handoff, edit, save, reload, history, restore, all downloads, preview and local AI draft. Unit tests covered scope and forged evidence. |
| Teach Once | Save from completed run, edit, pick revision, bind inputs, replay, approve, compare, restore, duplicate, delete | Browser covered save, edit, select, bind, read and write replay. Backend covered request retries and approval reuse. Compare, duplicate and deletion received code inspection. |
| GitHub Intelligence | Select repository, choose bundle, import, select commits, show a patch, request public detail | Local controls covered in Chromium. Public remote, cache and edge cases are tracked separately. |
| Document Intelligence, Memory, MeetingFlow | Source text upload, open source evidence, approve action, transcript context selection | Synthetic sources used in browser plus existing backend suite. |
| ScreenCoach | Capture, local file, OCR, cancel and clear | Existing tests and fresh file-based OCR. Native display permission and picker review remain open. |
| Diagnostics and Settings | Local readiness, module navigation, responsive controls | HTTP, baseline browser and existing unit tests. |

Detailed control inventory remains partial. Untested control and assistive-technology combinations require a further audit.
