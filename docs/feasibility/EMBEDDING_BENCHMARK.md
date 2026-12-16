# Local embedding benchmark

The model is `qwen3-embedding:0.6b`, Q8_0, Apache-2.0 and 1,024 dimensions. Ollama reported 639,150,858 installed bytes and manifest SHA-256 `ac6da0dfba84a81fdbfbaf330198c33cd77c4cdfc53e8bc50eb581914a15621d`. The existing Windows i7-12650H machine ran the model on CPU. The dedicated Ollama 0.40.22 runtime was bound to `127.0.0.1:11435` in local-only mode. Ollama is configured to keep one model resident.

| Trial | Wall time | Ollama reported load |
| --- | ---: | ---: |
| Initial standalone embedding, Ollama-reported total | 3,289 ms | 3,201 ms |
| Embedding a Hindi question after generation | 1,654 ms | 1,462 ms |
| Warm English embedding | 96 ms | 6 ms |
| Warm batch of six synthetic passages | 863 ms | 15 ms |
| Warm simple generation | 1,338 ms | 38 ms |
| Simple generation after embedding | 3,662 ms | 2,137 ms |

The six-item batch measured 6.95 passages per second. The runtime probe recorded eight host samples, with 4,598 MiB minimum available RAM and 55.7% maximum observed whole-host CPU utilization. The process-name RSS sample reported 96 MiB. Peak model-resident memory remains unverified. Benchmark numbers include model swaps where measured and vary with runtime residency and other machine activity.

Run the live measurement against the dedicated local instance with `backend/.venv/Scripts/python.exe benchmarks/knowledge/scripts/measure_runtime.py`. The raw JSON is at `test-output/part-03/benchmarks/runtime.json`. Document retrieval and answer comparisons are recorded separately in [the evaluation results](../../benchmarks/knowledge/results/README.md).
