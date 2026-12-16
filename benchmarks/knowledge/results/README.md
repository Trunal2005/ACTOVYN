# Part 03 knowledge evaluation results

Measured on 15 December 2026 with the existing Windows laptop, the dedicated CPU-only inference configuration and original synthetic files. The labels are provisional. No human claim-support review was performed.

## Development and independent evaluation

The final development run before the browser-discovered answer guard checked eight cases against six source files and passed eight with hybrid retrieval. An initial comparison against the original held-out split was interrupted by Windows console encoding after partial results were visible. That split is exploratory. The independent `fresh` split uses a separate corpus of four files and four questions. Application retrieval and answering were frozen before the `fresh` run. [Evaluation procedure](../README.md) · [Case definitions](../datasets/fresh.json)

| Fresh split mode | Hit@1, Hit@3, Hit@5, MRR@5, recall@5, nDCG@5 | Median retrieval | Answer checks | Median end-to-end | Literal quotes |
| --- | --- | ---: | ---: | ---: | ---: |
| Keyword | 1.000 each | 5 ms | 4/4 | 1,236.5 ms | 4/4 |
| Semantic | 1.000 each | 926.5 ms | 3/4 | 6,091 ms | 5/5 |
| Hybrid | 1.000 each | 934 ms | 3/4 | 6,211 ms | 5/5 |

All three modes passed three answerable cases, including a two-source conflict. Keyword abstained on the single unanswerable case. Semantic and hybrid returned a literal quote about the intake window for a question about who approved the schedule. Evidence validity and answer relevance can therefore diverge. Each mode made four generation calls. The fresh comparison establishes no ranking advantage for hybrid on this sample. The no-evidence model baseline and validation-disabled ablation were not run.

Fresh corpus median timings were 33 ms for upload, 188 ms for extraction, 24 ms for chunking, 344 ms for the keyword stage and 668.5 ms for embedding. Median queue wait was 3,085.5 ms. This test observed a 163,840-byte SQLite database containing five 4,096-byte vector payloads. Median hybrid answer generation was 4,046.5 ms. [Runtime measurement](../../../docs/feasibility/EMBEDDING_BENCHMARK.md)

## Exploratory ten-case comparison

The nine-source corpus includes a Hindi passage and an Excel workbook. Each ranking mode scored 1.000 on Hit@1, Hit@3, Hit@5, MRR@5, recall@5 and nDCG@5. Median search latency was 5 ms for keyword, 816 ms for semantic and 810 ms for hybrid. Each answer mode passed eight of ten checks. That included the Hindi and XLSX cases, and both unanswerable cases failed to abstain in each mode. All 11 citations per mode matched the supplied excerpts and recorded hashes. One failed response cited a valid statement that the role was unassigned. The other used an irrelevant backup detail to answer a travel reimbursement question. The hybrid median end-to-end latency was 6,390.5 ms. Indexing resulted in 12 vectors and a 167,936-byte SQLite database.

The raw files are written to `test-output/part-03/benchmarks`, including per-case evidence, source locations, stage times, answer texts and excerpt hashes. The fresh-run SHA-256 values for `retrieve.py` and `indexing.py` were `136509bb232a14ee891a2bb84d50f5db138e9b9aafcbe244a17ac84734843f45` and `ac7134bf25f35d9b5f48b3b018ae362c85f804bc30988251405239f5994ff95d` respectively.
