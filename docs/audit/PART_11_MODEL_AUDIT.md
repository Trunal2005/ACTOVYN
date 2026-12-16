# Part 11 model audit

| Component | Actual check | Authority |
| --- | --- | --- |
| AIR v1 | Hash-checked recorded model reproduced all 54 frozen predictions. A fresh fit on the original 108 rows produced identical numeric bytes. | Diagnostics and explicit shadow comparison |
| AIR v2 | Five local candidates fitted on 218 rows. The selected numerical release passed digest, schema, known-class and probability-parity checks. | Diagnostics and explicit shadow comparison |
| Qwen3 1.7B | Pinned Q4_K_M local GGUF identified by digest. Actual paired structured-output audit and browser advisory calls ran on CPU. | Candidate intent and plan advice |
| Gemma 3 1B | Allowlisted local artifact and Ollama metadata checked. Quality comparisons for this part used the pinned Qwen baseline. | Existing optional local inference |
| Qwen3 Embedding 0.6B | Local pinned provider returned two vectors from synthetic text, with dimension and latency recorded. | Scoped retrieval |
| Native Whisper, Silero and Tesseract | Readiness checked. English and Hindi audio and new English, Hindi and mixed OCR screens processed locally. | Evidence before review and validation |
| Agent and Model Lab | Existing six workflows exercised under controlled fixtures and verified approvals. Raw model disagreement remains visible separately from the registered draft preview. | Server-owned workflow registry and approval validation |

A verified inference artifact does not establish fine-tuning capability. No compatible base-training checkpoint or LLM-training stack was installed. No optimizer step or adapter was produced. Independent human review and less controlled evaluation remain pending.

Provider evidence (local run evidence) · Registry reproduction (local run evidence)
