# Artifact Studio architecture

Artifacts live in ACTOVYN’s private SQLite knowledge store with an explicit collection key. Each save appends structured content and a provenance snapshot. Restoring a revision appends another revision. Stale edits fail the expected-revision check. Existing browser drafts can be imported explicitly and deduplicated.

A draft can start from manual input, selected persisted evidence or a compatible completed Agent result. Local Qwen can suggest an outline and select from supplied evidence IDs. The server verifies citations against current persisted excerpts and saves cited revision information. The model receipt marks the generation route and confers no write authority.

Export reads a saved revision and persists its verified file bytes and digest together. PDF uses ReportLab, local Inter and the existing PDF parser and rasterizer. DOCX and PPTX use editable Office structures. XLSX preserves editable values and stores formula-like input as text. Markdown and plain text use UTF-8. File-size and content limits apply. The browser offers a structured preview for all content and a rendered PDF page preview. Advanced charts, sophisticated Office layouts and PDF complex-script shaping remain limited.
