# Part 09 research and dependency verification

## Storage, generation and evidence

SQLite transactions keep revision metadata and file bytes consistent. Storing bounded files in the existing private database avoids duplicate managed paths and makes revision deletion atomic. Structured output renders locally. Office library output is editable and parsed again before the API returns a successful export. Git bundles offer a portable history boundary with no checkout. Browser zoom testing records CSS zoom separately from native zoom and effective viewport width. [SQLite transactions](https://sqlite.org/lang_transaction.html) · [Git bundle](https://git-scm.com/docs/git-bundle) · [Git show](https://git-scm.com/docs/git-show) · [MDN device pixel ratio](https://developer.mozilla.org/en-US/docs/Web/API/Window/devicePixelRatio)

## Zero-cost dependency verification

The Windows/Python 3.13 wheels below were downloaded directly from PyPI’s file host, verified against published SHA-256 values, inspected for licensing, and installed offline. The combined download was 7,242,479 bytes. They use the existing CPU, memory and disk, with no dedicated accelerator, external runtime, commercial account or subscription. Test and browser execution on the existing machine exercised the package set.

| Dependency | Version | License verified | Wheel size |
| --- | --- | --- | --- |
| [ReportLab](https://pypi.org/project/reportlab/4.4.4/) | 4.4.4 | BSD | 1,954,981 bytes |
| [python-docx](https://pypi.org/project/python-docx/1.2.0/) | 1.2.0 | MIT | 252,987 bytes |
| [python-pptx](https://pypi.org/project/python-pptx/1.0.2/) | 1.0.2 | MIT | 472,788 bytes |
| [openpyxl](https://pypi.org/project/openpyxl/3.1.5/) | 3.1.5 | MIT | 250,910 bytes |
| [lxml](https://pypi.org/project/lxml/6.0.2/) | 6.0.2 | BSD with bundled third-party notices | 4,010,347 bytes |
| [XlsxWriter](https://pypi.org/project/XlsxWriter/3.2.9/) | 3.2.9 | BSD-2-Clause | 175,315 bytes |
| [et-xmlfile](https://pypi.org/project/et-xmlfile/2.0.0/) | 2.0.0 | MIT | 18,059 bytes |
| [charset-normalizer](https://pypi.org/project/charset-normalizer/3.4.4/) | 3.4.4 | MIT | 107,092 bytes |

See the wheel verification records (local run evidence) and package licence inventory (local run evidence). Existing Git for Windows, Inter, Pillow, PyPDF, PDFium, Chromium and cloud-disabled Ollama were reused.

GitHub’s public REST API permits unauthenticated public reads with a published hourly limit. The app makes an explicit read only after the user requests a refresh. Public networking is optional and local modules work offline. [GitHub rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) · [Pull request files](https://docs.github.com/en/rest/pulls/pulls#list-pull-requests-files) · [Issue comments](https://docs.github.com/en/rest/issues/comments#list-issue-comments)

Benchmark fixtures and labels were frozen ahead of the run. Hybrid routing and raw model calls use the same requests for comparison. Production policy gates and data binding are assessed separately. No training or post-run benchmark tuning was performed. [Evaluation leakage guidance](https://scikit-learn.org/stable/common_pitfalls.html)
