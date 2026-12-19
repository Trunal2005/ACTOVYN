# ACTOVYN

**Beyond Answers. Into Action.**

ACTOVYN is a Windows-first, local AI workspace for documents, meetings, code and screen evidence. It helps you trace answers back to sources, review and approve local actions, and save reusable workflows. Two supervised intent classifiers support research and diagnostics. VYN is the articulated 3D workspace companion.

![ACTOVYN landing page, captured from the running Part 23 application](docs/screenshots/part23-landing.webp)

[Windows quick start](#windows-quick-start) · [Watch the demo](#watch-the-demo) · [Custom ML](#custom-machine-learning) · [Current release candidate](https://github.com/Trunal2005/ACTOVYN/releases/tag/v0.1.0-rc.3)

## Watch the demo

[![Watch the ACTOVYN product demo](frontend/public/assets/demo/poster.webp)](https://github.com/Trunal2005/ACTOVYN/releases/tag/v0.1.0-rc.1)

[Current narrated Part 23 showcase, 1:05](https://github.com/Trunal2005/ACTOVYN/releases/download/v0.1.0-rc.3/ACTOVYN-Part-23-showcase.mp4) · [Current captions](https://github.com/Trunal2005/ACTOVYN/releases/download/v0.1.0-rc.3/captions.vtt)

[Historical quick showcase, 1:19](https://github.com/Trunal2005/ACTOVYN/releases/download/v0.1.0-rc.1/ACTOVYN-product-showcase.mp4) · [Historical narrated walkthrough, 5:51](https://github.com/Trunal2005/ACTOVYN/releases/download/v0.1.0-rc.1/ACTOVYN-full-walkthrough.mp4) · [Captions and transcript](docs/final/VIDEO_DEMONSTRATION.md)

The walkthrough records an earlier ACTOVYN interface with synthetic data. The live application includes the Part 22 visual refinements and Part 23 reliability updates. After installing, run the optional media provisioning command and open the [local player](http://127.0.0.1:8000/demo) for chapters, captions and offline playback. [Media setup](scripts/demo_video/README.md)

## What you can do

| Workspace | Example |
| --- | --- |
| Document Intelligence and Intelligent Memory | Index local files, inspect exact passages and save scoped notes or supported findings. |
| MeetingFlow | Import a transcript or use optional local Whisper, then correct and review the current transcript before approving extracted tasks. |
| ScreenCoach | Select or share a frame, crop or redact it before submitting, and inspect local OCR evidence. |
| GitHub Intelligence and Architecture Analyzer | Inspect a saved repository snapshot, local Git bundle, symbols, diffs and static Python or JS/TS relationships. |
| Action Agent and Teach Once | Bind source records, inspect an exact write preview, approve the local change and save a reusable workflow with fresh bindings. |
| Artifact Studio | Edit source-linked revisions and export PDF, DOCX, PPTX, XLSX, Markdown or plain text. |
| Smart AI Engine and Model Lab | Inspect provider readiness, local run measurements, AIR classifications and bounded research results. |

## Application gallery

[Full landing page](docs/screenshots/part23-landing-full.webp) · [Mobile landing page](docs/screenshots/part23-landing-mobile.webp)

| Workspace | Action Agent |
| --- | --- |
| ![Synthetic ACTOVYN workspace](docs/screenshots/part23-workspace.webp) | ![Action Agent in isolated acceptance workspace](docs/screenshots/part23-action-agent.webp) |
| **Document citation** | **Model Lab** |
| ![Document Intelligence with inspected citation](docs/screenshots/document-intelligence.webp) | ![Model Lab research workspace](docs/screenshots/part23-model-lab.webp) |
| **MeetingFlow** | **ScreenCoach** |
| ![MeetingFlow in isolated acceptance workspace](docs/screenshots/part23-meeting-flow.webp) | ![ScreenCoach in isolated acceptance workspace](docs/screenshots/part23-screen-coach.webp) |
| **Artifact Studio** | |
| ![Artifact Studio in isolated acceptance workspace](docs/screenshots/part23-artifact-studio.webp) | |

[Capture provenance](docs/screenshots/README.md) · [Part 23 reliability and acceptance](docs/development/PART_23_PROGRESS.md) · [Academic package](docs/final/deliverables/part23/README.md)

## Architecture

```mermaid
flowchart LR
  UI["React workspace and VYN"] --> API["FastAPI on loopback"]
  API --> Store["SQLite records and FTS5 evidence"]
  API --> Providers["Ollama, Whisper and Tesseract"]
  API --> AIR["AIR diagnostics and assisted read proposals"]
  API --> Policy["Scoped workflow registry"]
  Policy --> Approval["Exact human approval for writes"]
  Approval --> Store
  Store --> Verify["Persisted result verification"]
  Verify --> Exports["Versioned local exports"]
```

| Layer | Implementation |
| --- | --- |
| UI and character | React, TypeScript, Vite, Three.js and local WebGL with reduced-resource modes |
| Backend and storage | Python, FastAPI, SQLite, FTS5 and scoped vector retrieval |
| Local inference | Ollama with pinned Qwen3 generation and embedding models, plus optional pinned Gemma |
| Local media | whisper.cpp and Silero VAD for speech, Tesseract for OCR |
| Supervised training | scikit-learn for training, verified numerical JSON parameters for runtime diagnostics |

Hybrid routing is the production default. Assisted routing is an explicit read-only experiment. The server validates workflow inputs and scope before compiling a plan. A write requires explicit approval of the exact preview and a read-back of the persisted effect. [Architecture and data flow](ARCHITECTURE.md) · [Agent permissions](docs/security/AGENT_PERMISSIONS.md)

## Custom machine learning

AIR v1 uses character TF-IDF and logistic regression. AIR v2 uses word TF-IDF and multinomial naive Bayes. Both were trained for ACTOVYN intent classification and ship as checksum-verified numerical parameters. The generation, embedding, and speech models are externally pretrained. [Training, model cards and reproduction](ml/README.md)

| Bounded evaluation | Reported result |
| --- | --- |
| AIR v1 original frozen set | 50/54 |
| AIR v1 and v2 on the same newer frozen set | Both 57/63. AIR v2 macro F1 was 0.901. Single-draft recall rose from 3/7 to 7/7. |
| Retained operation selection and fresh scoped read contracts | 15/16 operations and 14/14 contracts |
| Assisted reads, Part 13 replay | Hybrid 18/21 and assisted 21/21 |
| Assisted reads, Part 13 fresh provisional cohort | Hybrid 12/14 and assisted 14/14 |
| Isolated approval regression | Four authorized consumptions and zero observed unauthorized writes or duplicate consumptions in the cited run. |
| Part 20 AVE candidate verification | Neural 69.17% on 840 SQuAD-derived cases, 85.71% on 280 authored cases. |
| Part 20 scoped measurement execution | Improved deterministic 80/80, AVE gated 70/80, Part 19 route 40/80. |

The evaluations are small and substantially synthetic. End-to-end timings depend on the local model, hardware and workload. Independent annotation remains open. [Evaluation evidence](docs/research-results/README.md) · [Current regression and acceptance](docs/development/PART_17_PROGRESS.md)

### Neural next-action research

Part 18 trained a separate 566-parameter neural evidence policy from random initialization. It predicts the next action from observed retrieval state and in-scope candidate features. It matched a linear model on all 54 held-out synthetic states. A separate isolated SQLite experiment measures verified read completion and abstention. Model Lab exposes scores for synthetic cases. A separate CPU pilot fine-tuned 30,720 SmolLM2 adapter parameters in 84 updates. Valid held-out JSON rose from 0/36 to 30/36 with the same prompt, and exact proposals scored 0/36. The adapter stays in research. [Training, datasets and evidence](ml/part18/README.md) · [Acceptance and costs](docs/development/PART_18_PROGRESS.md)

Part 19 tests compact planning choices. Its tiny-fit adapter reached 11/160 exact on raw generation and 18/160 with constrained decoding, below the threshold for further training or deployment. Part 19 also follows the restricted Part 18 30/30 evidence-or-abstention comparison with a matched, bounded SQLite measurement benchmark. Neural, linear, lexical, deterministic, embedding and hybrid rankers each succeeded on 60/60 synthetic cases with the same verifier, including six clarifications and six abstentions. The new ranker is available for live synthetic scoring in Model Lab. Production uses its existing hybrid routing and approval rules. [Training code, datasets and model cards](ml/part19/README.md) · [Measured results and limitations](docs/development/PART_19_PROGRESS.md) · [Model Lab screenshot](docs/screenshots/part19-model-lab.webp)

Part 20 trains the 307-parameter AVE evidence verifier with SQuAD 2.0-derived claims and authored numeric evidence cases. It reduces false support relative to the linear comparator on the external cohort while increasing incorrect refusals. The improved deterministic reader outperformed the AVE-gated route in actual scoped SQLite execution. AVE stays experimental, with live diagnostic predictions in Model Lab. [Model and dataset cards](ml/part20/README.md) · [Evaluation and costs](docs/development/PART_20_PROGRESS.md) · [AVE Model Lab](docs/screenshots/part20-model-lab.webp)

Part 21 reproduced AVE's ten incorrect refusals and verified six out of seven document formats using a licensed human-authored passage. It fixed a confirmed telephone-number grounding defect. The deterministic research reader remains the stronger observed practical approach, and production hybrid routing retains its existing role. Independent human review, physical microphone and screen-picker acceptance, native toolbar zoom and Narrator remain open. [Current acceptance](docs/development/PART_21_PROGRESS.md) · [Model inventory](docs/final/MODEL_INVENTORY.md) · [Known limitations](docs/final/KNOWN_LIMITATIONS.md)

## Windows quick start

Install Git for Windows, PowerShell 7.4 or later, Python 3.13 x64 and a Node version supported by Vite 7, such as Node 22.12 or later in the 22.x line.

```powershell
git clone https://github.com/Trunal2005/ACTOVYN.git
cd ACTOVYN
```

1. Double-click **[SETUP_ACTOVYN.cmd](SETUP_ACTOVYN.cmd)** to install pinned core packages and build the frontend.
2. Double-click **[START_ACTOVYN.cmd](START_ACTOVYN.cmd)** to open the [local workspace](http://127.0.0.1:8000/workspace).
3. Use **[CHECK_ACTOVYN.cmd](CHECK_ACTOVYN.cmd)** to inspect providers and **[STOP_ACTOVYN.cmd](STOP_ACTOVYN.cmd)** to stop launcher-owned services.
4. Use **[START_DEMO_ACTOVYN.cmd](START_DEMO_ACTOVYN.cmd)** and **[STOP_DEMO_ACTOVYN.cmd](STOP_DEMO_ACTOVYN.cmd)** for the synthetic workspace on port 8013.

Core deterministic workflows, transcript import and keyword retrieval work after setup. Ollama model weights, native speech, OCR, the demo MP4s and the machine-learning training environment are optional separate provisions. Setup can use the network for packages and explicitly chosen downloads. Provisioned everyday runtime uses loopback. [Installation and providers](docs/INSTALL.md)

## Repository map

| Directory | Contents |
| --- | --- |
| [frontend](frontend) and [backend](backend) | Workspace UI, API, local providers and workflow execution |
| [ml](ml) and [benchmarks](benchmarks) | Training code, verified registry and evaluation material |
| [scripts](scripts) and [demo](demo) | Windows setup, production, media and synthetic fixtures |
| [docs](docs) | Architecture, setup, evidence and handoff |

## Privacy, cost and limitations

Ordinary workflows handle data locally. Imported text is treated as untrusted input, scoped records are validated, and writes require exact human approval. The public repository excludes personal data, native models and raw captures. Public GitHub import or refresh uses network access when explicitly requested. Mandatory additional runtime cost is **₹0**, assuming existing hardware, electricity and connectivity. [Security policy](SECURITY.md) · [Zero-cost policy](ZERO_COST_POLICY.md)

The agent supports six registered workflows. Local LLM reasoning and natural Hindi or Hinglish transcription have documented limits. AIR evaluation remains provisional, assisted reads remain experimental, and ACTOVYN contains experimental locally fine-tuned SmolLM2 adapters; none is deployed as the production planner. Unrestricted desktop control is unavailable. Physical microphone, native Windows screen sharing, Narrator, and browser toolbar zoom require separate acceptance checks. Native Office rendering passed on a short synthetic sample. Longer and chart-heavy layouts need broader checks. [Known issues](KNOWN_ISSUES.md) · [Manual acceptance](docs/final/MANUAL_ACCEPTANCE.md)

[User guide](docs/final/USER_GUIDE.md) · [Synthetic demo](docs/final/DEMO.md) · [Acceptance](docs/final/ACCEPTANCE.md) · [Academic materials](docs/final/README.md) · [Viva guide](docs/final/VIVA_GUIDE.md) · [Release notes](CHANGELOG.md) · [Licensing](LICENSING.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
