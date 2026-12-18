# Third-party notices

Part 08 adds no third-party packages, typefaces, model weights, UI assets, runtime services, or hardware. The existing Inter and Instrument Serif OFL notices remain in `frontend/public/fonts/`. The project reused the existing native providers and browser tooling. The supplied layout archive was consulted as a visual reference.

Part 05 uses MIT-licensed whisper.cpp v1.8.3, converted Whisper weights, and optional MIT-licensed Silero GGML VAD. The workstation downloads verified upstream files for local use. TypeScript 5.9.3 (Apache-2.0) was already installed. The Hindi FLEURS test recording is credited to Google FLEURS and its contributors under CC BY 4.0. See [sources and downloads](docs/research/PART_05_RESEARCH.md).

Part 04 adds no redistributed third-party dependencies, runtime assets, or model weights. Optional public GitHub sources keep their original licensing terms.

- **pypdf 6.13.0** uses BSD-3-Clause. The Windows setup downloaded a 345 kB universal Python wheel. [PyPI release metadata](https://pypi.org/project/pypdf/6.13.0/)
- **Qwen3-Embedding-0.6B** uses Apache-2.0. Part 03 pins Ollama's `qwen3-embedding:0.6b` Q8_0 distribution at 639,150,858 bytes of reported installed model size. [Qwen model card](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) · [Ollama model distribution](https://ollama.com/library/qwen3-embedding:0.6b)

- **Stipple Orb Landing** by Kedhareswer Naidu is the MIT-licensed visual reference supplied under `ui`. Part 01 used a custom Fibonacci-sphere canvas. Part 01B uses an original static CSS horizon.
- **React Bits** BlurText and the AnimatedContent adaptation use [React Bits' MIT + Commons Clause terms](./frontend/src/components/react-bits/LICENSE.md). The source variants are [BlurText](https://reactbits.dev/text-animations/blur-text) and [AnimatedContent](https://reactbits.dev/animations/animated-content).
- **Inter** and **Instrument Serif** are served locally. Their SIL Open Font License texts are stored alongside the font files under `frontend/public/fonts`.
- **Swagger UI** is vendored at 5.32.0 with its Apache-2.0 license and notice under `backend/app/static`. Its assets are served from the local FastAPI process.
- The public static VYN images are renders from the locally authored procedural rig. The supplied character sheet stays local.
- Three.js 0.183.2 is [MIT licensed](https://github.com/mrdoob/three.js/blob/dev/LICENSE). The runtime loads it as a local lazy bundle. The `@types/three` 0.183.1 development declarations and their transitive packages retain their MIT, Apache-2.0, or BSD-3-Clause terms in the npm lock and package distributions. The procedural VYN meshes and stage geometry were authored locally for ACTOVYN.
- Ollama remains an existing local installation. The verified Gemma 3 1B variant is subject to the [Gemma Terms](https://gemma.ai/resources/terms/), and Qwen3 1.7B is [Apache 2.0](https://huggingface.co/Qwen/Qwen3-1.7B). Weights are not distributed with ACTOVYN.
- npm and pip package releases are resolved in the package and requirements lockfiles. Package distributions retain their own license metadata.
# Part 07A OCR additions

| Component | License and provenance | Verified artifact size |
| --- | --- | ---: |
| Tesseract 5.4.0.20240606 Windows x64 | Apache-2.0. UB Mannheim distribution named by upstream. Microsoft package SHA-256 matched. Bundled library licenses remain governed by their upstream terms. | 50,175,248 bytes |
| tessdata_fast 4.1.0 English | Apache-2.0. Official release tag. | 4,113,088 bytes |
| tessdata_fast 4.1.0 Hindi | Apache-2.0. Official release tag. | 1,122,751 bytes |
| Pillow 12.2.0 | MIT-CMU and bundled dependency notices. PyPI CPython 3.13 Windows x64 wheel. | 7,081,266 bytes |
| pypdfium2 5.15.2 | BSD-3-Clause, Apache-2.0 and bundled PDFium notices. PyPI Windows x64 Python 3 wheel. | 4,187,589 bytes |
| 7-Zip 26.06 | LGPL and bundled notices. Official Windows x64 distribution. Used only as a portable development extractor. | 1,659,704 bytes |

Verified December 15, 2026. The packages are free for this use and run locally without account or billing. No installers were executed successfully. The provider was verified on the existing Windows CPU using the installed Python environment. Release checksums used for provisioning are recorded in `scripts/dev/setup-ocr.ps1`. [Tesseract package manifest](https://raw.githubusercontent.com/microsoft/winget-pkgs/master/manifests/u/UB-Mannheim/TesseractOCR/5.4.0.20240606/UB-Mannheim.TesseractOCR.installer.yaml) · [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast/tree/4.1.0) · [Pillow](https://pypi.org/project/Pillow/12.2.0/) · [PDFium wrapper](https://pypi.org/project/pypdfium2/5.15.2/) · [7-Zip license](https://www.7-zip.org/license.txt)

## Part 07B

No package, model, external asset, runtime service or licensing change was introduced. Benchmark artifacts are locally authored synthetic data with ordinary installed Windows fonts used solely to render fixtures. The harness reused installed Chromium, Playwright, Pillow, PDFium, pypdf, Tesseract and the verified local Qwen models documented below. No font files were copied into the project.


## Part 09 document and spreadsheet writers

The pinned local Python packages added in Part 09 include ReportLab 4.4.4 (BSD), python-docx 1.2.0 (MIT), python-pptx 1.0.2 (MIT), openpyxl 3.1.5 (MIT), lxml 6.0.2 (BSD and bundled third-party terms), XlsxWriter 3.2.9 (BSD-2-Clause), et-xmlfile 2.0.0 (MIT), and charset-normalizer 3.4.4 (MIT). Retain the upstream license files distributed in each package, including lxml’s bundled notices, when redistributing the runtime. The existing Git for Windows binary and local Inter font were reused.

[Upstream versions, resource use and license evidence](docs/research/PART_09_RESEARCH.md)

## Part 10 training libraries

Local supervised development uses scikit-learn 1.7.2, NumPy 2.3.5, SciPy 1.16.3, joblib 1.5.3 and threadpoolctl 3.6.0 under BSD-3-Clause upstream licenses and their applicable bundled notices. Retain the complete supplied terms for redistribution of package binaries, particularly numerical components bundled in NumPy and SciPy. The application's inference path consumes trained numerical JSON and does not require these packages in its runtime lock.

[Dependency and wheel evidence](docs/research/PART_10_RESEARCH.md)

## Part 11

AIR v2 numerical weights were fitted on the local machine from synthetic prompts and the previous training split. Part 11 reused the existing Part 10 local Python modules and verified Ollama, embedding, speech, OCR, and export packages. No new third-party packages or pretrained weights were acquired. Existing attribution and distribution conditions still apply. [Research and verification](docs/research/PART_11_RESEARCH.md)

## Part 12 inventory

No new libraries, tools, models, fonts, assets, services or licenses were added. The release verification used only the already installed local toolchain. See the [Part 12 cost report](docs/development/PART_12_PROGRESS.md#zero-cost-compliance-report).

## Part 13 inventory

No new dependencies, model weights, fonts, assets, runtime services or licenses were required. Standard-library SQLite backup and existing production runtime and browser tools were reused. [Part 13 cost report](docs/development/PART_13_PROGRESS.md#zero-cost-compliance-report)

## Part 15 recording tools

The workstation reused its existing Windows System.Speech voice and Chromium installation, Playwright, and FFmpeg 7.1 as already installed with imageio-ffmpeg 0.6.0. The producer renders locally from measured speech files and recorded browser clips. Only rendered narration, browser footage and captions are included in the release. No voice binary, browser, Playwright runtime, FFmpeg executable or model weights are redistributed as demonstration assets. [Windows System.Speech](https://learn.microsoft.com/en-us/dotnet/api/system.speech.synthesis.speechsynthesizer) · [Playwright license](https://github.com/microsoft/playwright/blob/main/LICENSE) · [FFmpeg licensing](https://ffmpeg.org/legal.html) · [imageio-ffmpeg license](https://github.com/imageio/imageio-ffmpeg/blob/main/LICENSE)

## Part 18 local training

The optional CPU training environment uses the separate [hash-pinned wheel lock](ml/part18/requirements-windows-cpu.lock). The [wheel audit](ml/part18/training-dependencies.json) identifies each training-only distribution, license and size. Package licenses remain in their distributed wheels. The production runtime does not import those training packages.

The planning research uses Hugging Face's [SmolLM2-135M-Instruct checkpoint](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/12fd25f77366fa6b3b4b768ec3050bf629380bac), published under [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). The original pretrained weights and tokenizer are retrieved separately by explicit local provisioning. ACTOVYN's numerical adapter format holds the resulting projection updates. Benchmark data is newly authored synthetic material. The separate model and project reuse terms continue to apply.

## Part 20 evidence research

The SQuAD 2.0 research files are distributed by Pranav Rajpurkar, Robin Jia and Percy Liang under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), with passages sourced from Wikipedia. ACTOVYN derives candidate support annotations from the original human question and answer records and provisional alternative candidates. The downloaded text remains in local excluded storage. The repository publishes sample IDs, file digests, evaluation summaries and original ACTOVYN code. [Official data and license](https://rajpurkar.github.io/SQuAD-explorer/index.html) · [Part 20 dataset manifest](ml/part20/dataset-manifest.json)
