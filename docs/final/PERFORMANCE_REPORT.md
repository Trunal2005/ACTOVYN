# Part 21 measured performance

Measurements use the existing Windows 11 x64 laptop, i7-12650H with 16 logical threads, approximately 15.68 GiB RAM, and existing RTX 3050 Laptop GPU. Local service probes used CPU inference. Times are single-workstation observations under the recorded mixed local workload.

| Surface | Measured result |
| --- | --- |
| Fresh setup, existing package caches | 158.94 s |
| Fresh synthetic cold launcher including seed | 17.03 s |
| Repeated warm launcher, existing fixture | 9.46 s |
| Browser landing and workspace navigation | 1.65 s and 1.03 s to visible heading and fonts |
| Other checked workspace routes | 0.34–0.93 s (single navigation each) |
| Qwen pinned CPU reply | 2.40 s wall, 2.09 s provider-reported load, 0.247 s prompt evaluation, 0.048 s generation, two tokens |
| Human-authored source indexing | 0.86–5.64 s per uploaded format |
| Native synthetic screenshot OCR | 2.50 s, four recognized regions |
| Actual ScreenCoach guidance | 4.05 s, expected reference present |
| Local Whisper synthetic English WAV | 7.17 s for 8.615 s audio, one segment containing expected invoice text |
| Browser public-document upload, answer and abstention | 14.54 s |
| Corrected uploaded-audio transcript to persisted draft | 11.35 s, excluding earlier transcription |
| Browser repository import, cited question, architecture and refresh | 32.81 s |
| Export of verified approved draft | PDF 0.726 s; XLSX 0.696 s from click to stored export response, both downloaded and digest checked |
| Deterministic and AVE frozen replay | Median 20.70 ms and 21.58 ms for bounded reads |
| AIR v1 and v2 prediction | Median 0.282 ms and 0.063 ms; classifier only |
| Landing VYN | One visible canvas, 60 requestAnimationFrame intervals, median 16.60 ms and p95 16.80 ms in headless Chromium |
| Isolated server idle CPU | 0.0% over one 3 s process sample; working set 68,284,416 bytes, peak observed working set 68,308,992 bytes |

The public SQuAD format questions took 7.86–10.57 s before the corrective filter. The unsupported telephone-number question initially made an unnecessary model call; the new filter refused in 0.149 s in the same isolated store retest and the positive answer still succeeded in 6.58 s. Whole-system peak memory and a separately controlled warmed Qwen throughput series were not instrumented. Browser frame intervals describe scheduling rather than GPU rendering throughput.

[Launcher](evidence/part21/fresh-launcher.json) · [Providers](evidence/part21/provider-performance.json) · [Browser timings](evidence/part21/browser-navigation.json) · [VYN and contrast](evidence/part21/vyn-accessibility.json) · [Process resources](evidence/part21/idle-resource.json) · [Approved artifact export](evidence/part21/approved-export.json)
