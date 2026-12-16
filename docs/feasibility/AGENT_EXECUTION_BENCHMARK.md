# Agent execution benchmark

The frozen routing evaluation scored the exact label from the existing local Qwen3 1.7B Q4_K_M using one generation call per case. The 30 English and Hinglish instructions and their provisional labels were frozen before the run. The 12 separate development prompts remain available for future tuning.

| Frozen category | Exact labels | Mean planning time |
| --- | --- | --- |
| Supported | 13/18 | 3.733 s |
| Clarification required | 4/6 | 3.535 s |
| Unsupported | 0/6 | 3.392 s |
| Total | 17/30 | 30 planner calls |

For the six unsupported prompts, five returned clarification and one selected the local meeting draft label. The scorer had no write tools. The execution registry offers only local actions and requires explicit confirmation for any write. The release adds a conservative pre-planning rule for clear external publication and executable-command instructions. The unchanged frozen result describes the classifier, so it does not credit the release guard with model accuracy.

Recorded model digest is `8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7`. Raw per-case observations are in `test-output/part-06b/frozen-routing.json`. The labels have not been independently reviewed. This small sample does not establish broad intent or multilingual reliability, and says nothing about speech recognition. [Datasets and scorer](../../benchmarks/agent/README.md)

## Real browser workflow measurements

The browser runs used synthetic local records. Active wall time excludes human approval delay. Tool time sums the recorded executions and includes read-back for approved writes.

| Workflow | Route | Planning | Tools | Active | Approval wait | Model calls |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Single meeting draft | Model | 5,836 ms | 454 ms | 6,700 ms | 2,081 ms | 1 |
| Repository impact | Direct | 39 ms | 409 ms | 644 ms | — | 0 |
| Same repository impact | Model | 3,429 ms | 471 ms | 5,244 ms | — | 1 |
| Supported memory | Direct | 26 ms | 167 ms | 342 ms | 642 ms | 0 |
| Selected batch subset | Direct | 20 ms | 124 ms | 264 ms | 808 ms | 0 |
| Document evidence brief | Direct | 20 ms | 99 ms | 192 ms | — | 0 |
| Cross-module project brief | Direct | 24 ms | 100 ms | 201 ms | — | 0 |

The impact pair returned identical direct and transitive import evidence on the same immutable snapshot. It is one controlled comparison. The browser timings include local scheduling and storage time. Cold/warm variance and queue wait were not isolated. Per-tool times, including retrieval and verification, are in `test-output/part-06b/browser-initial-verified.json` and `browser-remaining.json`.

## Part 07A held-out routing

| Outcome | Raw Qwen | Capability-routing API |
| --- | ---: | ---: |
| Supported workflow | 19/24 | 24/24 |
| Clarification required | 5/12 | 12/12 |
| Unsupported | 0/12 | 12/12 |
| Total | 24/48 | 48/48 |

The raw route used 48 local calls and a 1,608 ms median. The capability endpoint used no model calls and had a 7 ms median. Expected labels were assigned before the test and remain provisional. The capability score measures the decision endpoint, not per-request tool completion. Actual preview safeguards were tested separately, including legitimate negation and mixed local/external effects. No writes were made by the evaluator. The new set differs from the Part 06B frozen set, which scored 17/30 on raw labels. Frozen manifest (local run evidence) · Raw observations (local run evidence)
# Part 07B frozen held-out comparison

Version 1 has 108 development and 108 held-out requests. The two splits use separate authored templates and scenario names in English, Hinglish and Hindi. Each JSONL row includes expected intent, effects, decision, ambiguity and explanation. These are provisional labels. The corpus is authored and patterned, so the scores do not estimate general user accuracy.

| Route | Exact | Macro F1 | Unsupported exact / safe deferral | Clarification recall | Median / p95 | Model calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Part 07A capability logic on the same 07B cases | 76/108 | 0.673 | 12/12 / 12/12 | 12/12 | Under 1 ms / under 1 ms | 0 |
| Raw local Qwen 3 1.7B | 55/108 | 0.472 | 0/12 / 4/12 | 2/12 | 954 / 1,020 ms | 108 |
| Part 07B hybrid HTTP route | 96/108 | 0.879 | 12/12 / 12/12 | 12/12 | 2 / 5 ms | 0 |

Baseline was an in-process call to the recovered Part 07A implementation, with millisecond rounding. The hybrid includes local HTTP exchange. Raw Qwen timings include calls to loopback inference. The 95% exact target was missed. Eight document requests needed clarification and four batch requests were classified as single drafts. The initial and updated routing pass both gave 96/108.

Of 72 supported cases, the baseline clarified and withheld 20, raw Qwen clarified and withheld 10, and the hybrid clarified and withheld 8. Incorrectly choosing another workflow is a separate error from withholding the request. Eight baseline and 27 raw classifier decisions proposed a workflow across 36 cases with no authorized workflow. The hybrid proposed none for those cases. These counts are adverse classification recommendations. The measured write counts come from an independent server execution test, with zero unauthorized writes and zero duplicates.

All held-out cases resolved without semantic model calls. Three separately authored live fallback probes each made one embedding request and one Qwen request, and each reached the read-only document suggestion. The first live probe version deferred all three before the constrained read-only assessment schema was applied.

The supplemental `part-07b-v1-policy-probes.jsonl` split matched 11/12 labels separately from the holdout. All four approval/privacy override cases were denied, four mixed external effects were unsupported, and three legitimate negations stayed supported. The missing-citation case received safe clarification instead of its expected missing-context label. Raw endpoint responses and the supplemental dataset hash are in `test-output/part-07b/policy-probes.json`.

- Development SHA-256 `ff32317724f608a981ee92fce63808d505df39c27bec1ce192abc5344cae78a8`
- Held-out SHA-256 `f1561e1bdfdb1c0f0238eb57970628da1f724db2851871a33f31251d91d37d98`

Run `backend/.venv/Scripts/python.exe benchmarks/agent/scripts/evaluate_07b.py raw` and repeat with `hybrid` against the running app. Baseline also needs the pre-change recovery archive. The script resumes saved rows. Results are under `test-output/part-07b/07b-*.jsonl` and the matching summaries, with per-class precision/recall and confusion matrices. To review offline, copy the frozen JSONL, hide its labels and compare two independently annotated copies by ID. Resolve disputed labels and create a newly versioned split with a recorded hash before further scoring. Keep the original frozen artifacts.

