# Part 15 product demonstration

## Source and publication

The workstation source lives at `C:/projects/ACTOVYN`. It has no Git metadata. The canonical reviewed Git checkout for this workstation is `C:/projects/ACTOVYN/test-output/part-14/publication`. Its history and public remote started this milestone at `b055bcdf2d76dde84a20bff8a4bdbc4b41405c96`. Future publication starts in that checkout or a fresh clone of public `main`. Commit and push only reviewed changes from that history.

The original production process used the workstation build and its own data. Comparing the published runtime paths found seven changes at that commit. Three were the public-safe procedural VYN fallback renders. The other changes covered the production origin allowlist, bundled research, production startup and renderer wording. The workstation keeps its supplied character artwork and its private design and data directories. Synchronize only reviewed application changes, recording source, synthetic fixtures and generated public metadata into the workstation. The two trees intentionally retain different static fallback art.

## Recording, playback and review

The recordings come from the actual built application on the dedicated loopback port 8013. The browser profile and store are disposable and contain only synthetic dispatch fixtures. The browser blocks requests outside that port. The recorded cursor responds to actual pointer events. Raw clips, data, downloads and speech intermediates stay outside Git.

The player at `/demo` serves the two explicitly provisioned MP4 files through a fixed same-origin allowlist. It provides local English captions, a transcript and chapter seeking. The landing page links to the player without fetching either MP4. Fresh checkouts provide a setup message when the optional downloads are absent. [Playback and reproduction](../../scripts/demo_video/README.md)

The complete walkthrough follows the fictional dispatch case through local inference, document evidence, Whisper transcription and review, static repository analysis, approved agent execution, a template replay, memory, ScreenCoach, a saved artifact, AIR diagnostics and VYN guidance. The short cut extracts selected real sequences. The edit adjusts pacing. These recordings do not change the measured benchmark outcomes or the existing manual acceptance status.

The installed desktop English voice supplies speech via local Windows System.Speech. FFmpeg 7.1 from the existing imageio-ffmpeg 0.6.0 installation provides H.264, AAC and local filter support. Playwright finalizes each recording as its browser context closes. Narration is aligned from measured PCM segments and re-encoded to AAC. [Playwright videos](https://playwright.dev/python/docs/videos) · [Windows speech](https://learn.microsoft.com/en-us/dotnet/api/system.speech.synthesis.speechsynthesizer) · [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html) · [Native HTML video](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/video)

## Zero-Cost Compliance Report

Actual additional expenditure and mandatory additional runtime cost were ₹0. The existing Windows voice, Chromium, Playwright and local FFmpeg were reused. No encoder binary, voice package, weights, paid fonts, stock media or music joined the repository. The public release uses the existing GitHub repository. Provisioning is explicit and local playback has no network dependency. [GitHub release assets](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)

## Verification

The final masters are 5:51 and 1:19, both at 1440 × 810 and 30 fps. The final showcase retains the visible citation, exact approval preview, redacted OCR and verified PDF download. Each chapter was sampled for visual review. Automated validation decoded both streams, checked caption timing, measured audio levels, and bound each master to a SHA-256 digest. [Technical results](PART_15_VIDEO_VALIDATION.json) · [Product handoff](../final/VIDEO_DEMONSTRATION.md)
