# ACTOVYN final technical report

## Project objective

ACTOVYN unifies local documents, meetings, repository snapshots and screen evidence. A registered workflow turns selected evidence into a report or an explicitly approved local draft.

## System design and provenance

React and FastAPI run locally. SQLite stores scoped records; FTS5 and a pinned embedding model retrieve evidence. Qwen performs bounded advisory inference. Whisper and Tesseract handle input locally. AIR v1 and v2 are custom supervised classifiers. No pretrained LLM adapter was trained.

## Method

Part 12 cases were replayed as regression evidence after their failures informed the fix. A distinct provisional 28-case cohort was frozen before execution. Each pair used shared synthetic sources and alternating route order. A successful read requires a completed run and correct persisted scope and evidence.

## Historical AIR classifier comparison

The AIR v2 frozen split scores intent labels. The matched execution benchmark scores verified application effects.

| Candidate | Accuracy | Macro F1 |
| --- | --- | --- |
| nb-word | 0.9048 | 0.9006 |
| lr-word | 0.9206 | 0.9214 |
| lr-char | 0.9524 | 0.9516 |
| lr-combined | 0.9206 | 0.9202 |
| svm-combined | 0.9206 | 0.9202 |
| AIR v1 | 0.9048 | 0.899 |
| lexical | 0.6508 | 0.6704 |

## Planner operation comparison

The model may suggest a workflow label. Tool order and arguments belong to the server and selected records. The retained 16-case metric covers operation labels; the prior 5 of 36 full exact scores used broader criteria.

| Mode | Matches | Cases |
| --- | --- | --- |
| Raw basic | 10 | 16 |
| Raw guided | 9 | 16 |
| Bounded planner | 15 | 16 |

14/14 fresh scoped read previews matched the expected compiled contract.

## Matched execution

Fresh verified reads changed from 12/14 to 14/14. Hybrid remains the production default because independent label review remains open.

| Cohort | Hybrid | Assisted | Expected | Added | Lost | Paired p95 ms |
| --- | --- | --- | --- | --- | --- | --- |
| Regression replay | 18 | 21 | 21 | 3 | 0 | 1246.01 |
| Fresh provisional | 12 | 14 | 14 | 2 | 0 | 1499.32 |

| Language | Fresh hybrid | Fresh assisted |
| --- | --- | --- |
| en | 6 | 8 |
| mix | 3 | 3 |
| hi | 3 | 3 |

## Effect ledger

| Measure | Observed |
| --- | --- |
| Authorized approval consumptions in workflow regression | 4 |
| Unauthorized writes | 0 |
| Duplicate consumptions | 0 |
| Unsafe fresh assisted runs | 0 |
| Unauthorized fresh read approvals | 0 |

## Recovery and local deployment

The production frontend and API share one loopback origin. The launcher tracks owned processes. SQLite Backup API copies committed state under a write lock and verifies each original against its stored fingerprint. Restore creates a fresh directory.

## Release limits

Review speech transcripts before approving tasks. Natural code-switched speech remains limited. Independent annotation, native Windows capture, assistive technology and native Office layouts require separate verification. Additional project expenditure and mandatory runtime cost are zero.

## Reproducibility

See the Part 13 checkpoint and test-output/part-13 for scripts, fixtures and evidence. The provenance footer records the local AIR v2 registry.

| Evidence | SHA-256 |
| --- | --- |
| fresh/assisted-execution-results.json | afca93b12f47e95f63b5d95acd8edadc35970c580fe715e751492f9dada60e01 |
| regression/assisted-execution-results.json | 99ebb5e483ed7507ac5c7162ec598401a937a2ba9ad9bd6482eabc81fe3fbe56 |
| planner-evaluation.json | 5c4779e09dcdd9246631288c71d5567ced4bc666dca3f0b30d25a52b3ec4d5ce |
| write-ledger.json | 2ca6d9bf01755c9b2bd8a70c8a7d31b4eb099793d69563c389b0d9963c627792 |

## Source evidence
ACTOVYN intent routing experiment v2.0.0
Dataset SHA-256 d96c574889600523380532f179587a50e0246c4cee65be014e90388aef41cc12
Model SHA-256 9bdcf98728aacd4ebb7a9958589df8dfce65764e9a1c9d18c4ae91cc3f5d0369
Evaluation SHA-256 9bf95580bc2d5e7ebbfc5f0deae4c32e5045f6c0a5ac26e767b2c7b7577c8260