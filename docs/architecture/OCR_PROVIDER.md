# Local OCR provider

English and Hindi run through Tesseract 5.4.0.20240606 on the local CPU, with one machine-local OCR lock and an OMP limit of two threads. Screen images are decoded as static PNG, JPEG or WebP, dimension-checked again on the server, flattened to RGB and written to Tesseract over stdin. The provider parses TSV into frame-local line regions, clips the accepted dimensions, and caps the output. The screen API does not write captured pixels to disk.

PDFs preserve embedded text. The existing disposable parser renders at most the first three empty-text pages per indexing attempt, with bounded rendering resolution and a per-page OCR deadline. Indexed OCR lines keep the original page number, region coordinates, confidence and extraction method. Reindexing retries the same bounded process. Protected PDFs remain unsupported.

The supported Windows setup pins the upstream language files and a checksum-verified Windows distribution. It extracts the binary and runtime libraries without running the installers. The Python wheels are in the existing requirements lock. From the project root run `pwsh -File scripts/dev/setup-ocr.ps1` to provision or `pwsh -File scripts/dev/setup-ocr.ps1 -VerifyOnly` to probe the installed files. [Package verification](../../THIRD_PARTY_NOTICES.md)
