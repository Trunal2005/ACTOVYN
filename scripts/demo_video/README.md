# Record the ACTOVYN walkthrough

The generator uses real Playwright browser recordings, local Windows speech synthesis, and local FFmpeg. Each chapter is saved after its browser context closes. The cursor overlay follows real pointer events and only exists in recording sessions. The edit adjusts chapter pacing to fit the narration. It includes no simulated results, background music or desktop footage.

## Prerequisites

Use the Windows production build, Python with Playwright and pypdf, an installed Chromium browser, the optional native OCR and Whisper providers, and the verified local Ollama model. Supply an FFmpeg build with H.264, AAC, drawtext and loudnorm support through `--ffmpeg` or PATH. The existing Windows imageio-ffmpeg 0.6.0 installation supplied FFmpeg 7.1 on the production workstation. Use `--webm` for optional VP9 and Opus exports. A generic desktop voice supplies narration through System.Speech. No voice binary is distributed.

## Record in an isolated store

Build the frontend first. From the root of a normal checkout start the production runner in a separate terminal. Use a new directory for each new demonstration. You can set `ACTOVYN_OCR_HOME` and `ACTOVYN_SPEECH_HOME` to an existing verified provider installation.

```powershell
$env:ACTOVYN_KNOWLEDGE_DIR = Join-Path (Get-Location) 'test-output/part-15/video/isolated-knowledge'
backend/.venv/Scripts/python.exe scripts/serve_actovyn.py --port 8013 --recording-demo
```

With the dedicated process running, use the following in another PowerShell terminal. Set the browser path for your installation first.

```powershell
$browser = 'C:/Program Files/Google/Chrome/Application/chrome.exe'
$out = 'test-output/part-15/video'
python scripts/demo_video/narration.py "$out/narration"
python scripts/demo_video/record.py $out --browser $browser --keep-going
python scripts/demo_video/assemble.py $out
python scripts/demo_video/validate.py "$out/final"
python scripts/demo_video/public_assets.py "$out/final"
```

The recorder seeds its initial collection through the explicit demo initializer. It blocks browser network requests outside port 8013 and keeps generated files and run identifiers under `test-output`. Completed raw chapters are reused. Retry a selected failed chapter with `--chapter <id>`. Use `--replace-chapter` explicitly for an existing clip. Record dependent chapters in the documented order or keep the existing dedicated store and recording state. Assembly refuses to overwrite an existing final output directory. Use `--final <new-directory>` to keep an earlier master while assembling a new edit.

The editable narration is in [chapters.json](chapters.json) and [showcase.json](showcase.json). Each caption's timing comes from the corresponding spoken PCM segment. [Playwright recording](https://playwright.dev/python/docs/videos) Â· [Local speech synthesis](https://learn.microsoft.com/en-us/dotnet/api/system.speech.synthesis.speechsynthesizer) Â· [FFmpeg documentation](https://ffmpeg.org/documentation.html)

## Watch offline

From a fresh public checkout, run `python scripts/demo_video/provision.py` to explicitly download the two public MP4s and verify their checksums. The command can be restricted with `--cut short` or `--cut full`. Open [the local video page](http://127.0.0.1:8000/demo). Local playback uses range requests and requires no internet after provisioning.
