# ACTOVYN local user guide

From the project root, build the frontend when source changes and use PowerShell 7.4 or later to start the production app. The project uses the installed backend virtual environment and Vite build, and it checks the pinned default model on local startup.

```powershell
Push-Location frontend
npm run build
Pop-Location
pwsh -File scripts/start-actovyn.ps1 -OpenWorkspace
```

When you finish, run `pwsh -File scripts/stop-actovyn.ps1`. It handles only verified processes started by the launcher. If a development backend owns port 8000, stop it from its existing terminal before starting the production app. Logs for launcher-owned processes live in `.actovyn-run`. [Workspace](http://127.0.0.1:8000/workspace) · [API docs](http://127.0.0.1:8000/docs)

- **Workspace and Settings.** Choose a local task from the workspace, check runtime status, and adjust VYN motion, quality or visibility in Settings. The workspace can run local text and extraction jobs or deterministic word count.
- **Document Intelligence and Intelligent Memory.** Select a collection. Upload local files and wait for indexing, then select sources, search evidence or ask a question. Open the cited passage to check it. Save user-authored notes or approved facts with an optional document reference.
- **MeetingFlow.** Import text or a supported WAV, or explicitly record with your microphone. Select the language and transcribe locally. Correct the transcript and mark the current version reviewed before approving a task from audio. Play a timestamp to compare text to speech.
- **ScreenCoach.** Select a screenshot or explicitly share a window. Capture a frame manually, crop and redact before analysis, then review the OCR. Stop sharing or clear the session when done.
- **GitHub Intelligence and Architecture Analyzer.** Select a local source directory and import it, then choose a snapshot and inspect its files, dependencies or source citations. Git history accepts a selected bundle. Public GitHub requests run only through the explicit import or refresh controls.
- **Action Agent and Teach Once.** Describe a supported task, choose a compatible workflow, and bind its inputs. For writes, inspect the exact local preview and confirm or cancel. Use the completed record to create a reusable template. Replay with fresh bindings and a fresh approval for writes.
- **Artifact Studio.** Add or assemble structured content, check the evidence and save a revision. Choose a format and export the saved revision. Revision history is scoped to the selected library.
- **Smart AI Engine.** Runtime shows provider state on this device. Research shows measured benchmarks, and Model Lab exposes local classifier and planner diagnostics. See [model readiness](http://127.0.0.1:8000/api/v1/planner/status) if inference is unavailable. Direct tools, cached evidence and transcript import remain available when their model-dependent features are unavailable.

## Backup and recovery

The default private store is `data/knowledge`. An explicitly supplied `ACTOVYN_KNOWLEDGE_DIR` replaces that path. The SQLite database includes snapshots, meeting audio and versions, evidence, agent history, templates, artifacts and verified exports. Original document blobs are stored in `originals`. Browser preferences belong to the browser profile and the serving origin. The model registry lives under `ml/registry` and Ollama weights are managed separately by Ollama.

```powershell
backend/.venv/Scripts/python.exe scripts/recover_knowledge.py backup data/knowledge ../actovyn-backup
backend/.venv/Scripts/python.exe scripts/recover_knowledge.py restore ../actovyn-backup ../actovyn-restored
```

Use new destination directories. The backup receipt `backup.json` marks a complete copy. To inspect the restored store, stop the production app and set `ACTOVYN_KNOWLEDGE_DIR` to the restored path before restarting. Clear the environment override and restart to return to the original store. Keep backups private because they contain the copied data. [SQLite Backup API](https://www.sqlite.org/backup.html) · [SQLite integrity checks](https://www.sqlite.org/pragma.html#pragma_integrity_check)
