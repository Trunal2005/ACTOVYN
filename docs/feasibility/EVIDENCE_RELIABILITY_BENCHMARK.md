# Part 07B evidence reliability

Run `backend/.venv/Scripts/python.exe benchmarks/evidence/measure_07b.py`. Its twenty synthetic cases include supported values, near-match identifiers, two sources that disagree, multiple supported facts, absent values, injected instructions, and an unrelated monetary amount. Expected answers and source IDs were authored with the cases. The benchmark sends every candidate ID to the production guard to model an over-inclusive selector. It measures the guard independently of model and retrieval latency.

| Metric | Before monetary fix | After |
| --- | ---: | ---: |
| Exact outcome and citations | 19/20 | 20/20 |
| Abstention recall | 12/13 | 13/13 |
| False abstention | 0/7 | 0/7 |
| Returned citations matching labels | 9/10 | 9/9 |
| Unsupported citations | 1/10 | 0/9 |

The test exposed a sentence with an unrelated customs charge beside reimbursement terminology. A monetary citation must now tie the amount to the requested kind of field. The same guard checks supplied identifiers and explicit evidence constraints. Current scope, source version, content digest and literal spans are verified against SQLite before a document answer is returned.

Separate Chromium tests used native Tesseract and live local Qwen for a screenshot and a scanned PDF. They verified the screenshot's region and abstained on a missing passcode. The PDF answer cited an indexed Tesseract excerpt and the document deletion removed it from search. Focused backend tests exercise forged IDs, modified quotes, collection isolation, stale versions and deleted sources.

The separate `benchmarks/evidence/live_07b.py` suite exercised seven authored questions through the real local API. Seven matched the expected outcome and sources. The three abstentions included an exact-symbol distractor and an injection-only document. The service returned five verified literal citations, including two sources in a conflict. Live Qwen participated in five questions and the server abstained before inference on two. Times ranged from 18 to 3,556 ms including API overhead. The isolated collection was removed at the end.

These fixtures have provisional author labels. Independent claim-support accuracy and generalized multi-source completeness remain unmeasured. Raw results and reference annotations are in `test-output/part-07b/evidence-policy*.json`, `evidence-live.json` and the benchmark scripts.
