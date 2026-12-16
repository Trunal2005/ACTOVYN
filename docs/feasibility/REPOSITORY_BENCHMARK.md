# Repository benchmark

The repository harness uses an original three-file Python fixture with two expected symbols, one internal import and an external import. It checks graph endpoints and source lines, exact symbol search, lexical retrieval and actual local embeddings. The Chromium workflow separately exercises Qwen and the citation inspector. Use the [benchmark commands](../../benchmarks/repositories/README.md) and the final [test report](../../TEST_REPORT.md).

| Operation | Observed elapsed time |
| --- | ---: |
| Local import, parse and keyword index | 44.1 ms |
| Static graph read | 10.8 ms |
| Exact symbol lookup | 8.9 ms |
| Keyword search | 26.5 ms |
| Four-passage CPU embedding batch | 3,969.8 ms |
| Semantic search | 1,280.4 ms |
| Public two-file GitHub import | 2,942.3 ms |
| Explicit public activity sync | 2,692.3 ms |
| Cached public activity read | 14.5 ms |

The expected static edge matched one of one, and both known symbols were recovered. Keyword ranked the expected file first. Semantic returned it at rank two on the single illustrative query. These are fixture measurements, with no repository-scale generalization. Peak memory, incremental-versus-full reindex benchmark and larger project profiling were not run. Raw JSON lives under `test-output/part-04/benchmarks`.
