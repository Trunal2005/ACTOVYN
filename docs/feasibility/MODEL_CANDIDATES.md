# Model candidates

- **Qwen3.5-4B** is a candidate for local planning and multimodal work. Evaluate quantized variants with realistic context lengths. A 4 GiB dedicated GPU may require CPU offload depending on weights and context.
- **Qwen3-1.7B** is a smaller candidate for short local classification or routing prompts. Evaluate structured output reliability and latency on CPU as well as GPU.
- **Whisper Base** is a candidate for local transcription. Evaluate real-time factor and transcription quality on the meeting corpus.
- **Multilingual MiniLM** is a candidate for local semantic retrieval. Check the specific multilingual checkpoint against the intended languages and retrieval queries.
- **Scikit-learn routing** is a candidate for a reproducible CPU baseline. Compare routing accuracy, uncertainty and failure handling against rules and small local models.

These are feasibility hypotheses. Confirm checkpoint licenses, memory, latency and quality in a later part. Part 01 downloaded and benchmarked no models.
Part 03 uses Qwen3-Embedding-0.6B as the pinned local embedding model. See the [embedding benchmark](EMBEDDING_BENCHMARK.md) and [dependency checks](../research/PART_03_RESEARCH.md).

