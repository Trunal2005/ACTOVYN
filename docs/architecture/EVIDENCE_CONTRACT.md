# Evidence contract

Part 05 stores transcript versions as separate knowledge sources. Meeting citations include stored line and time offsets where available. Historical versions retain evidence and current search uses only the latest source. [Meeting evidence](MEETING_EVIDENCE.md)

Part 04 applies query-specific requirements before and after Qwen span selection. Integrity proves the quote and snapshot identity. The requirement gate checks relevance and basic sufficiency for supported factual categories. A supported quote is still subject to semantic relevance limits. Repository evidence carries a path and line range under the selected snapshot and reuses the same resolver.

`POST /api/v1/knowledge/search` returns ranked evidence and the retrieval strategy used. `POST /api/v1/knowledge/ask` returns the result status, exact citations, warning, timings, and model when invoked. Both require a collection ID and accept selected source IDs. The inspector reads `/api/v1/knowledge/evidence/{evidence_id}?collection=...`.

An evidence object carries a persistent ID, collection ID, source ID and version, source type, display name, format-specific location, excerpt, SHA-256 hash and extraction method. `location` can represent a heading, page, line range, paragraph or sheet row.

For an answer, Qwen selects from temporary span IDs mapped to current retrieved evidence. The backend resolves each selection to original text and checks that the normalized quote is literal, the ID was included in the current question, and its stored excerpt and version still match. Unknown IDs, unapproved structured fields, and altered quotations fail validation. The rendered answer uses those exact spans and server-assigned references. An empty selection or a pending value for common value questions can produce an insufficiency response. When a selected explicit field has a different value in another supplied source, the response reports the conflict and shows both citations. Detection of indirect conflicts is limited. Shortened context is visible as a warning or partial result.
