# Installation

ACTOVYN primarily targets Windows x64. The publication workstation used Windows 11, PowerShell 7.4 or later, Python 3.13.5 x64, Node 26.13.1 and npm 11.20.0. Vite 7 requires a supported Node version, including Node 22.12 and later in the 22.x line. Use a current free Git for Windows installation. See the [quick start](../README.md#windows-quick-start) and [Vite prerequisites](https://vite.dev/guide/#scaffolding-your-first-vite-project).

The frontend npm lock resolves the browser packages. The Python environment uses the pinned requirements lock, including packages used by local testing. The fonts and offline API docs assets are included. Provisioning installs into the checkout's virtual environment and local npm directory.

## Launch and verify

Double-click SETUP_ACTOVYN.cmd once, then START_ACTOVYN.cmd. Setup checks the Python and Node versions, reuses matching package sets, and builds a fresh frontend. It installs the existing Python and npm locks into this checkout. It never provisions optional providers by default. CHECK_ACTOVYN.cmd verifies local package versions, provider capabilities and media fingerprints. STOP_ACTOVYN.cmd stops verified launcher-owned processes. Logs are in .actovyn-run.

For updates, run setup after pulling reviewed source, then restart the workspace. If a different checkout owns port 8000 or 8013, stop it using that checkout's stop command. The launchers use process-scoped PowerShell RemoteSigned and work from a Git checkout whose path contains spaces.

## Optional local models and native providers

Enable only the capabilities you need. CHECK_ACTOVYN.cmd reports each verified local model or asset before any download. Approximate Ollama payloads are Qwen3 1.7B generation at 1.4 GB and Qwen3 Embedding 0.6B at 0.64 GB, both under Apache 2.0. Gemma 3 1B is optional under the Gemma terms and uses about 0.82 GB. Whisper Small (190.1 MB), whisper.cpp Windows x64 (4.0 MB) and Silero VAD (0.89 MB) support local transcription and voice activity detection. See the provider guide for licenses. Tesseract OCR is optional. Its verification script and guide list its pinned Windows archive and English/Hindi data. The two optional walkthrough MP4s use about 20.23 MB combined and are project demonstration media. Use the explicit provisioning prompt to verify exact sizes and local presence before proceeding.

To opt into video setup, run the following command. The prompt describes the two files before initiating any download.

```powershell
pwsh -File scripts/setup-actovyn.ps1 -ProvisionDemoMedia
```

[Ollama Qwen3](https://ollama.com/library/qwen3) · [Qwen3 Embedding](https://ollama.com/library/qwen3-embedding) · [Gemma terms](https://ai.google.dev/gemma/terms) · [Media licensing](../LICENSING.md)

- **Ollama** uses the dedicated port 11435 and cloud-disabled settings. Start it with `pwsh -File scripts/dev/start.ps1 -Service ollama`, then run the following in a second PowerShell terminal only when provisioning is intended. The backend checks model tag and digest before inference. If a tag changes upstream, verify the checked digest rather than relaxing validation.
- **Speech** is optional. Use `pwsh -File scripts/dev/setup-speech.ps1` and check [readiness](http://127.0.0.1:8000/api/v1/speech/status). [Speech details](architecture/SPEECH_PROVIDER.md)
- **OCR** is optional. Use `pwsh -File scripts/dev/setup-ocr.ps1` and then the same command with `-VerifyOnly`. The extraction path requires the free tool described in the script, or an already installed compatible Tesseract. [OCR details](architecture/OCR_PROVIDER.md)
- **Browser verification** is optional. Install Playwright in a separate Python environment if needed and set `ACTOVYN_CHROMIUM` to an existing Chromium executable. [Production test guide](final/ACCEPTANCE.md)

```powershell
$env:OLLAMA_HOST = '127.0.0.1:11435'
ollama pull qwen3:1.7b
ollama pull qwen3-embedding:0.6b
```

Run the launcher after building the frontend. If port 8000 already has a dev server, stop that server from its original terminal first. Without the optional providers, the app still supports local deterministic workflows, transcript import, stored evidence and exports. Missing providers appear in Settings. Use an isolated `ACTOVYN_KNOWLEDGE_DIR` for tests and demo data.
