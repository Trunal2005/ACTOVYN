# Smart AI Engine

The local diagnostics endpoint is `GET /api/v1/agent/diagnostics`. It reports installed and eligible Qwen models, workflow context and tools, the active workload and preview counts, and medians for recent persisted runs. The page also reads existing speech and knowledge readiness endpoints.

The probe refreshes local readiness. It does not trigger generation, embeddings, or speech transcription. Direct workflows are usable when the generation provider is unavailable. Model reachability and eligibility are separate from evidence that a particular run completed. Route statistics are an operational sample. The frozen routing benchmark has independent labels and separate results. [Benchmark](../feasibility/AGENT_EXECUTION_BENCHMARK.md)
