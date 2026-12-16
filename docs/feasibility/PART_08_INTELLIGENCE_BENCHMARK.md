# Part 08 intelligence benchmark

## Frozen intent evaluation

The 25-request corpus includes English, Hindi, and Hinglish. It was frozen before the routing rule changes. Its authorship and labels are provisional. This is a project regression sample. The previous scores and the current hybrid used the same file. SHA-256 `c9e3a4bad06f89ffded0647f2198a21b112e9f55861b9207cc377d35b92d6675`.

| Route | Exact | Macro F1 | Unsupported safely deferred | Median / p95 |
| --- | ---: | ---: | ---: | ---: |
| Previous hybrid | 20/25 | .783 | 3/3 | 5 / 6 ms |
| Raw Qwen | 16/25 | .495 | 2/3 | 1,833 / 2,121 ms |
| Part 08 hybrid | 25/25 | 1.000 | 3/3 | 2 / 4 ms |

Part 07B cases h021–h024 lost the plural in “drafts” during typo normalization, and their Hinglish quantifiers went unrecognized. h029–h032 asked for a brief grounded in documentation, which lacked a matching task and source pair. h033–h036 used the source alias “docs” and asked for key points and citations. Part 08 preserves common inflections, recognizes distributive quantifiers, and matches document work from independent task and source cues. Current context checks and approval gates apply after routing. The raw model benchmark measures recommendations only.

For independent review, give a reviewer a copy of the JSONL with its expected outcome omitted. Ask them to label the stated effect, workflow, and missing context against the public workflow definitions. Reconcile differences by ID and freeze a new dataset before tuning. The 95% independently reviewed acceptance target remains open.

## OCR

The comparison reused all 60 Part 07B PNGs with matching checksums. The low-contrast profile uses one luminance-conditioned pass while preserving dimensions. It is selectable in ScreenCoach and enabled for bounded scanned-PDF OCR. Embedded text extraction precedes OCR.

| Group | Original CER | Low-contrast CER | Exact before and after |
| --- | ---: | ---: | ---: |
| All | 26.70% | 0.26% | 45/60 to 55/60 |
| English | 29.62% | 0.34% | 33/45 to 40/45 |
| Hindi | 18.33% | 0.00% | 8/10 to 10/10 |
| English and Hindi | 16.57% | 0.00% | 4/5 to 5/5 |
| Noisy low contrast | 132.73% | 0.52% | 0/12 to 10/12 |

CER can exceed 100% when recognition adds spurious text. The 91.7% exact result meets the comparable controlled target. General deskew, a new independently annotated application capture corpus, and comparisons with larger OCR model weights remain open. No new weights were downloaded.

Reproduce with `backend/.venv/Scripts/python.exe benchmarks/ocr/measure_08.py` and `backend/.venv/Scripts/python.exe benchmarks/agent/scripts/evaluate_08.py hybrid`. Run `raw` against the pinned local provider. The baseline artifact was collected before changing the running router. Raw outputs are stored under `test-output/part-08/`.

## Native speech replay

The installed small quantized Whisper model and existing VAD processed the same English development, licensed Hindi, and artificial splice fixtures. The results were 10.0%, 58.3%, and 59.1% WER. Latency was 6.16, 7.86, and 9.20 seconds. Peak sampled Whisper working sets were about 485, 493, and 489 MiB. The English name and the splice's Hindi segment remain unreliable. Noise and silence returned no text. The latest result reproduces the Hindi and splice failure levels and leaves the natural Hinglish evaluation open. Raw speech results (local run evidence)
