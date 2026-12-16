# Local OCR evaluation

The smoke fixture is generated from original text by `benchmarks/ocr/fixtures.py`. The separate held-out image descriptions are in `datasets/held_out.json`. Chromium shapes the synthetic Hindi and mixed-language cases using the installed Windows font. The fonts are not copied into the project. Evaluate with the existing virtual environment after provisioning OCR.

```powershell
backend/.venv/Scripts/python.exe benchmarks/ocr/fixtures.py
python frontend/tests/part_07a_ocr_fixtures.py
backend/.venv/Scripts/python.exe benchmarks/ocr/measure.py
python frontend/tests/part_07a_browser.py
```

CER and WER use Unicode NFC and collapse whitespace, preserving case, punctuation and technical identifiers. Expected region bounds are computed from the rasterized ink in the synthetic English fixtures. No human bounding-box annotation was collected. Raw measurements live under `test-output/part-07a`.
