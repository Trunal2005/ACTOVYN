# ACTOVYN

**Beyond Answers. Into Action.**

ACTOVYN is a Windows-first AI workspace for working with documents, meetings, code snapshots and screen evidence on your own machine. VYN is the local 3D workspace companion. Version **0.1.0** is an initial public release candidate with core functionality verified and [manual acceptance pending](docs/final/MANUAL_ACCEPTANCE.md).

![ACTOVYN production workspace and local runtime status](docs/screenshots/workspace.png)

## Watch ACTOVYN in action

[![Play the ACTOVYN product showcase](frontend/public/assets/demo/poster.webp)](https://github.com/Trunal2005/ACTOVYN/releases/tag/v0.1.0-rc.1)

[Download the short showcase](https://github.com/Trunal2005/ACTOVYN/releases/download/v0.1.0-rc.1/ACTOVYN-product-showcase.mp4) · [Download the complete walkthrough](https://github.com/Trunal2005/ACTOVYN/releases/download/v0.1.0-rc.1/ACTOVYN-full-walkthrough.mp4) · [Recording and offline playback guide](scripts/demo_video/README.md)

Both cuts record real browser interactions in a disposable synthetic workspace. After setup, run `python scripts/demo_video/provision.py` and open [the local demo player](http://127.0.0.1:8000/demo) for chapter navigation, English captions, and the transcript.

| Workflow | What you can do |
| --- | --- |
| Documents and memory | Index local files, inspect cited passages, and save scoped notes or approved findings. |
| MeetingFlow and ScreenCoach | Transcribe with optional local Whisper, inspect timestamps, and run optional local OCR on a manually selected frame. |
| Repositories and architecture | Inspect selected local source, Git bundles, snapshot changes and static Python or JS/TS dependencies. Public GitHub imports are explicit. |
| Action Agent and Teach Once | Run registered workflows with bound inputs. Review the exact preview before confirming any local write. Save a completed run as a reusable template. |
| Artifact Studio | Save revisions and export PDF, DOCX, PPTX, XLSX, Markdown or plain text. |

## Run on Windows

Use Python 3.13 x64, PowerShell 7.4 or later, Git, and a Node release supported by Vite 7. The publication workstation used Python 3.13.5, Node 26.13.1 and npm 11.20.0. [Full setup and optional providers](docs/INSTALL.md)

```powershell
git clone https://github.com/Trunal2005/ACTOVYN.git
Set-Location ACTOVYN
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.lock
npm --prefix frontend ci
npm --prefix frontend run build
pwsh -File scripts/start-actovyn.ps1 -OpenWorkspace
```

[Workspace](http://127.0.0.1:8000/workspace) · [Local API docs](http://127.0.0.1:8000/docs) · [Local health](http://127.0.0.1:8000/api/v1/health)

Stop launcher-owned services with `pwsh -File scripts/stop-actovyn.ps1`. Online access is needed to provision packages and optional models. Ordinary runtime uses loopback and remains usable without the optional providers. GitHub hosts the source and documentation.

## Architecture and measured results

The React and TypeScript frontend uses a same-origin FastAPI backend. SQLite persists scoped records and full-text evidence. Ollama supplies optional pinned local inference. The server owns workflow compilation and approval; AIR v1 and v2 are separately trained ACTOVYN intent classifiers.

```mermaid
flowchart LR
  UI["Local browser · React + VYN"] --> API["Loopback FastAPI"]
  API --> Store["Scoped evidence · SQLite / FTS5"]
  API --> Local["Local providers · Ollama, Whisper, Tesseract"]
  API --> AIR["AIR intent diagnostics"]
  API --> Plan["Registered workflow and exact approval"]
  Plan --> Store
  Store --> Export["Versioned local artifacts"]
```

[Smart AI Engine screenshot](docs/screenshots/engine.png) · [Document citation from the showcase](docs/screenshots/demo-citation.webp)

| Evaluation | Verified outcome |
| --- | --- |
| Part 13 replay, 43 scenarios | Hybrid 18/21 expected reads. Assisted 21/21. |
| Part 13 fresh provisional cohort, 28 scenarios | Hybrid 12/14 expected reads. Assisted 14/14. |
| Retained planner operations and fresh scoped read contracts | 15/16 operation labels. 14/14 compiled read contracts. |
| Isolated workflow effects | Four authorized approval consumptions. Zero unauthorized writes or duplicate consumptions. |

Assisted reads remain experimental and opt-in. The evaluation uses synthetic, provisionally labeled cases. Independent review remains pending. [Research summaries](docs/research-results/README.md) · [AI and training](ml/README.md) · [Architecture](ARCHITECTURE.md)

## Demonstrate and verify

[User guide](docs/final/USER_GUIDE.md) · [Synthetic demo](docs/final/DEMO.md) · [Academic deliverables](docs/final/README.md) · [Release notes](CHANGELOG.md) · [Data and security](SECURITY.md)

```powershell
npm --prefix frontend test
Push-Location backend
.venv/Scripts/python.exe -m pytest
Pop-Location
```

[Licensing status](LICENSING.md) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [₹0 policy](ZERO_COST_POLICY.md)
