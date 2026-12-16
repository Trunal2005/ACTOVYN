# Part 09 intelligence evaluation

## Intent classification

A frozen synthetic set contains 34 provisional, author-labelled English, Hinglish and other mixed-language requests covering six supported workflow families, ambiguity, missing context, negation, unsupported effects and denials. The runners do not start or approve workflows. No training was performed.

| Method | Exact | Unsupported safely deferred | Unsupported assigned a workflow | Supported deferred | Median | p95 | Model calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hybrid route, actual local API | 33/34 | 6/6 | 0 | 1 | 2 ms | 3 ms | 0 |
| Raw pinned Qwen classifier | 17/34 | 5/6 | 1 | 4 | 992 ms | 1322 ms | 34 |

The hybrid route asked for clarification on case 09-03, a valid request to draft a ticket from an already reviewed facilities follow-up and code reference. The raw model suggested a workflow for one unsupported request. Neither benchmark executed a workflow. Runtime safety and exact approval were measured in separate browser and SQLite ledger tests.

[Dataset](../../benchmarks/agent/datasets/part-09-v1.jsonl) · Hybrid records (local run evidence) · Raw records (local run evidence)

## OCR

Ten new synthetic screenshots use short English, Hindi and mixed language strings and known identifiers. They were rendered locally and scored in both original and low-contrast forms.

| Condition | Exact | Character error rate | Word error rate | Identifier matches |
| --- | ---: | ---: | ---: | ---: |
| Original | 9/10 | 0.303% | 1.852% | 10/10 |
| Low contrast | 8/10 | 1.515% | 5.556% | 9/10 |

The small controlled set and provisional labels limit what these results say about natural screens. Part 08 results retain their historical fixture provenance. Fresh natural capture samples, independent human annotation, and a fresh speech benchmark remain pending. [Fixtures](../../benchmarks/ocr/part_09_cases.json) · OCR records (local run evidence)
