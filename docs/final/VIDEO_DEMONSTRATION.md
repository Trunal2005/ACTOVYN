# ACTOVYN product demonstration

[Play locally](http://127.0.0.1:8000/demo) · [GitHub release downloads](https://github.com/Trunal2005/ACTOVYN/releases/tag/v0.1.0-rc.1) · [Repeat the recording and assembly](../../scripts/demo_video/README.md)

| Cut | Duration | MP4 size | English captions |
| --- | --- | --- | --- |
| Complete walkthrough | 5:51 | 16.56 MB | [VTT](../../frontend/public/assets/demo/ACTOVYN-full-walkthrough.vtt) · [SRT](../../frontend/public/assets/demo/ACTOVYN-full-walkthrough.srt) |
| Product showcase | 1:19 | 3.67 MB | [VTT](../../frontend/public/assets/demo/ACTOVYN-product-showcase.vtt) · [SRT](../../frontend/public/assets/demo/ACTOVYN-product-showcase.srt) |

Both cuts were captured from the production browser viewport at 1440 × 810 and encoded as 30 fps H.264 with AAC. The English narration uses the installed Microsoft David Desktop voice through local Windows System.Speech. The editable scripts are [walkthrough narration](../../scripts/demo_video/chapters.json) and [showcase narration](../../scripts/demo_video/showcase.json). [Chapter timestamps and transcript](../../frontend/public/assets/demo/chapters.json) · [Poster](../../frontend/public/assets/demo/poster.webp) · [Validation and SHA-256 digests](../development/PART_15_VIDEO_VALIDATION.json)

The recording uses a disposable synthetic dispatch scenario and was reviewed by chapter. The long cut demonstrates the cited cutoff, local transcription and transcript review, static source dependencies, the precise approval of a local draft, saved workflow replay, scoped memory, redacted OCR, a verified PDF export, model diagnostics and VYN guidance. The short cut highlights the citation, approval, OCR and verified export. The screen guidance includes an evidence abstention.

Run `python scripts/demo_video/provision.py` explicitly from the project root to retrieve and verify the release MP4s. The local player works offline after provisioning. The public media contains the procedural VYN artwork used by the public build, synthetic data and rendered narration. The private reference artwork, source store, local intermediary files and voice binaries stay off GitHub. Existing manual acceptance and independent benchmark review remain pending.
