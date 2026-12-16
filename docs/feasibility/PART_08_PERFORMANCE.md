# Part 08 performance

The Vite production build changed the initial JS entry from 485.71 kB to 436.52 kB, with gzip output moving from 155.05 kB to 141.57 kB. Knowledge, Repository Intelligence and MeetingFlow now load on demand. The same lazy renderer remains 540.10 kB minified and 140.66 kB gzip. Vite still reports it above its threshold.

The paired 60-image OCR benchmark measured original and low-contrast median times of 322.5 ms and 305.5 ms, with p95 of 572 ms and 412 ms. These are local sequential pair measurements from one run. CPU contention and cold start can change wall time. Peak memory and renderer inference overhead were outside this paired measurement.

The final held-out routing endpoint had a median of 2 ms and p95 of 4 ms. Raw Qwen took 1,833 ms median and 2,121 ms p95 on the same prompts. The hybrid routed these prompts without model fallback. A separate real ScreenCoach guidance request measured 5,235 ms end to end, with 78 input tokens, 11 generated tokens, and 22.3 tokens/s of generation. Ollama reported 3,171 ms loading, 520 ms prompt evaluation and 494 ms generation. Browser results (local run evidence)

These are laboratory and provider measurements. Field performance, browser interaction latency, page stability metrics and comparable GPU overhead are open.
