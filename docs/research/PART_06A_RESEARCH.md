# Part 06A reference checkpoint

- Ollama accepts a JSON Schema in `format`. The agent sends only the user's instruction to the pinned local model and validates the small intent response again in Python. Tool-calling is available, but tool selection and arguments for this workflow come from validated server-side context. [Structured outputs](https://docs.ollama.com/capabilities/structured-outputs) · [Tool calling](https://docs.ollama.com/capabilities/tool-calling)
- SSE is a one-way event transport. This iteration reuses HTTP polling with persisted sequence numbers, which also allows reconnect and history inspection. [MDN SSE](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)
- SQLite `BEGIN IMMEDIATE` serializes the approval, cancellation, and draft-write decisions. Inference and human wait occur outside write transactions. [SQLite transactions](https://www.sqlite.org/lang_transaction.html)
- Explicit scope, restricted tool arguments and independent human approval address tool misuse. Retrieved transcript and source text stay outside the planner prompt and cannot grant permission. [OWASP tool misuse](https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/) · [OWASP prompt injection](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)

These references introduce no runtime dependency or service.
