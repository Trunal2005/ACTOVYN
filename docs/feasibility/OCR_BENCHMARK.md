# OCR benchmark

Thirteen original synthetic images were held out from the browser smoke fixture. The suite uses published reference strings, Unicode NFC, and whitespace normalization. Case, punctuation and technical identifiers are preserved.

| Language | Images | Character errors | Word errors |
| --- | ---: | ---: | ---: |
| English, including a blank | 10 | 0/313 | 0/47 |
| Hindi | 2 | 0/60 | 0/11 |
| English and Hindi | 1 | 0/35 | 0/7 |

The blank image produced zero text regions. The generated single-line English ink bounds had mean box IoU of 0.990 against the best detected region. These are synthetic pixel bounds, with no independent human annotation. The benchmark median was 305 ms over a 167–434 ms range. A separately timed preprocessing call had a 10 ms median. Peak sampled OCR child RSS was 47,304,704 bytes (45.1 MiB).

The image-only PDF produced Tesseract evidence on page 1 in 1,009 ms of extraction wall time. The mixed PDF preserved pypdf text on page 1 and used Tesseract for page 2 in 724 ms. The invalid PDF was rejected. Actual indexed page citations, a local Qwen answer, and deletion were checked in Chromium. Rendering and OCR were not timed separately in the PDF pipeline. Hindi scanned PDFs and lower-quality document scans did not receive a separate corpus-level acceptance run.

Raw results (local run evidence) · [Reproduction](../../benchmarks/ocr/README.md)
# Part 07B profile comparison

Version 1 uses 12 authored base strings with five controlled variants apiece. It includes nine English sources and three existing browser-rendered Hindi or mixed base fixtures, with distinct current variant hashes. Clean, dark, small, blurred/compressed, and noisy low-contrast groups each have 12 images.

| Original profile group | Images | CER | WER | Exact |
| --- | ---: | ---: | ---: | ---: |
| All | 60 | 26.70% | 58.36% | 45 |
| English | 45 | 29.62% | 71.63% | 33 |
| Hindi | 10 | 18.33% | 30.91% | 8 |
| English + Hindi | 5 | 16.57% | 20.00% | 4 |
| Clean, dark, blurred JPEG, each | 12 | 0.26% | 3.28% | 11 |
| Small | 12 | 0.00% | 0.00% | 12 |
| Noisy low contrast | 12 | 132.73% | 281.97% | 0 |

Insertions can make edit rates exceed 100%. Original OCR took 154 ms median and 254 ms p95. Contrast normalization gave 42.63% CER and 103.93% WER on the same 60 images and remained opt-in. Both profiles had mean box IoU 0.972 on 18 synthetic ink boxes. Box annotations for the other variants and full detection precision/recall were unavailable. Peak sampled Tesseract child working set was 51.0 MiB.

On a separate 15-variant profile subset, grayscale, threshold, denoise and upscale gave 32.53%, 34.75%, 67.88% and 254.55% CER respectively. Original and contrast emitted zero regions on the separate blank image. The isolated edge suite adds two columns and a right-angle rotation. General deskew, reliable table reconstruction and handwriting remain unavailable.

PDF native runs preserved digital text and classified duplicate and blank pages. Before rotation fallback accepted a misleading OCR line, the scanned fixture took 788 ms end to end. After the confidence change it took 1,242 ms and recovered “Inspect dispatch panel before 17:30.” with a 270-degree retry. A second PDF covered Hindi, mixed text, a low-quality page and a 10-page budget case. The no-text and budget outcomes remained visible. The encrypted and malformed PDFs were rejected.

Run `backend/.venv/Scripts/python.exe benchmarks/ocr/measure_07b.py` after the existing Part 07A Hindi fixtures are available. Raw OCR, expected values, edit distances, profiles and PDF outcomes are in `test-output/part-07b/ocr-results.json` and `ocr-manifest-v1.json`.

The separate `benchmarks/ocr/application_07b.py` script checked 12 manually selected visible labels across three actual ACTOVYN UI captures with synthetic workspace data. It recognized 10 labels, including all four in ScreenCoach. These screens measure UI landmark recall only. Their results do not contribute to the fixture CER or WER. Outputs are in `test-output/part-07b/ocr-application-landmarks.json`.

