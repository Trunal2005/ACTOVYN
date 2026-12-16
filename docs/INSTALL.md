# Installation

ACTOVYN primarily targets Windows x64. The publication workstation used Windows 11, PowerShell 7.4 or later, Python 3.13.5 x64, Node 26.13.1 and npm 11.20.0. Vite 7 requires a supported Node version, including Node 22.12 and later in the 22.x line. Use a current free Git for Windows installation. See the [quick start](../README.md#run-on-windows) and [Vite prerequisites](https://vite.dev/guide/#scaffolding-your-first-vite-project).

The frontend npm lock resolves the browser packages. The Python environment uses the pinned requirements lock, including packages used by local testing. The fonts and offline API docs assets are included. Provisioning installs into the checkout's virtual environment and local npm directory.

## Optional local models and native providers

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
