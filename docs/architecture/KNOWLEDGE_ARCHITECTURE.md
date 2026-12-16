# Knowledge architecture

The browser sends bounded document uploads to FastAPI. A single durable worker extracts text in a time- and memory-bounded subprocess, preserves source coordinates, chunks the result, commits searchable text, and attempts local embeddings. Text is searchable while vectors are built. FastAPI enforces the selected collection and optional source IDs before ranking and again when reading evidence. VYN watches the live worker and question states through `/api/v1/knowledge/activity`.

## Formats and limits

| Format | Source locations and limitations |
| --- | --- |
| PDF | One-based page numbers. Supports existing text layers. Reading order can vary. Scanned pages have no searchable text without OCR, and encrypted PDFs are rejected. |
| DOCX | Heading names, paragraph ranges and table rows. Complex layout, embedded objects, and image-only content have limited coverage. |
| TXT and Markdown | UTF-8, line ranges and available headings. |
| CSV | Row numbers and available headers. |
| XLSX | Sheet, row and cell references. Formula output uses cached values. |

Uploads are capped at 25 MiB each. The browser accepts ten files per batch. Document limits include 300 PDF pages, 5,000 rows, 60,000 cells, 350,000 extracted characters and 320 chunks. Partial and failed processing are visible in the library. The semantic candidate scan is bounded to 4,000 vectors per query. The context sent to the generator is bounded to five chunks, 32 selectable spans and approximately 3,000 UTF-8 bytes of evidence. Narrow the collection or choose individual sources for large libraries.

## Storage and lifecycle

The default directory is `data/knowledge` outside the frontend asset tree. `ACTOVYN_KNOWLEDGE_DIR` can point to a separate private location. `knowledge.sqlite3` uses foreign keys, WAL and bounded busy waits. Schema version 1 creates collections, sources, chunks, vectors, jobs, query diagnostics, file cleanup tracking and optional FTS5 triggers. Version 2 adds durable job stage timings. Version 3 adds PDF page counts, populated during indexing. Startup resumes queued jobs, marks interrupted jobs as retryable failures and reconciles abandoned private files. Upload filenames are metadata. Originals are stored under generated IDs, SHA-256 detects duplicates within a collection, and replacement versions keep distinct source identities.

User-authored notes and explicitly approved facts are indexed through the same worker and can reference a document in their own collection. They support edit and delete. General chat does not automatically write to memory. Deleting a source removes associated keyword entries, vectors and evidence; original file removal is retried if interrupted. Source replacement keeps historical evidence inspectable until the corresponding version is deleted.

For a portable backup, stop the ACTOVYN backend and copy the entire knowledge directory to a private location. For an online backup, use a SQLite-consistent database backup plus coordinated original-file storage. Keep copies local and restore into a stopped backend.

## Retrieval

FTS5 BM25 provides lexical ranking, with term overlap as the fallback when FTS5 is unavailable. Dense search scans collection-local normalized 1,024-dimension float32 vectors using cosine similarity. Stored vectors include their model identity and digest. Hybrid search combines ranked lists through reciprocal rank fusion with k=60. Embedding fallback is visible in the response and readiness. Reindex a partial document after the embedding provider becomes available.

See the [evidence contract](EVIDENCE_CONTRACT.md) and [document security notes](../security/DOCUMENT_SECURITY.md).
