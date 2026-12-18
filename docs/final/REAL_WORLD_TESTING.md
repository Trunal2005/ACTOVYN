# Part 21 real-world document and workflow testing

## Human-authored public document

The existing SQuAD 2.0 v2.0 development file (CC BY-SA 4.0) supplied its Normans article passage and question ID `56ddde6b9a695914005b9628` (answer country). The same licensed excerpt was converted locally to seven files. The original downloaded text and generated files remain in excluded test storage. This is a format transport, extraction and grounding test of one underlying public passage. [Source and attribution](https://rajpurkar.github.io/SQuAD-explorer/index.html) · [Acquisition manifest](../../ml/part20/dataset-manifest.json)

| Format | Indexed | Actual answer and verified citation |
| --- | --- | --- |
| PDF (embedded text) | Yes | Correct |
| Scanned PDF | Yes, 10 chunks | Incorrect refusal, zero citations |
| DOCX | Yes | Correct |
| TXT | Yes | Correct |
| Markdown | Yes | Correct |
| CSV | Yes | Correct |
| XLSX | Yes | Correct |

All six positive answers included the expected country and a separately retrieved exact persisted citation. A deliberately unanswerable modern telephone-number question originally returned `answered` with a sentence about the historical person's political allegiance. The production quote-selection path accepted partial keyword overlap without a required contact value. The new explicit phone-number requirement excludes sentences lacking a phone-number field and plausible digit sequence. The same stored XLSX question returned `insufficient_evidence` with zero citations after the fix, and the known country question remained correctly answered. The browser repeated upload, answer, evidence inspection and abstention on the text version. Generalization to arbitrary unanswerable questions remains unproven.

## Browser workflow execution

All tests ran against a disposable local production service on port 8021. No personal knowledge directory was bound. The browser blocked external requests. The approved effects were synthetic test actions.

| Scenario | Actual outcome |
| --- | --- |
| A document upload, grounded answer, evidence inspector and abstention | PASSED after the scoped factual requirement fix |
| B imported synthetic English WAV, actual native local transcription, correction, extraction, review, exact approval and persisted issue draft | PASSED for file input; physical microphone unverified |
| C safe local directory import, code question and source highlight, dependency edge and immutable refreshed snapshot | PASSED |
| D imported synthetic screen image, native OCR, grounded guidance citing the expected region, clear session | PASSED for file input; native Windows screen picker unverified |
| E approved result to Artifact Studio, saved revision and all six exports | PASSED for synthetic content and digest checks |
| F saved direct and write workflow, fresh binding and exact approval | PASSED; stale confirmation hash rejected |

Native Office exported all eight pages/slides from the Word (1), Excel (3) and PowerPoint (4) versions of the downloaded table-based artifact. PDF rendering, document parsers, editable text objects, tables, digest checking and inert formula-like input were exercised. The inspected native contact sheet showed the short document and table layouts fitting their page boundaries. Complex chart-heavy layouts and manual editing remain unverified. Raw browser evidence and native exports remain excluded from Git.

The exact completed approved invoice draft was separately opened from Action Agent in Artifact Studio. Its paragraph matched the persisted approved preview; generated PDF and XLSX downloaded successfully, matched their export digests and reopened with the expected text. [Approved draft export](evidence/part21/approved-export.json)

[Document format results](evidence/part21/document-results.json) · [Telephone correction](evidence/part21/telephone-final.json) · [Browser document and meeting](evidence/part21/browser-documents-meeting.json) · [Repository](evidence/part21/repository.json) · [OCR guidance](evidence/part21/screen.json) · [Workflow replay](evidence/part21/workflows.json) · [Verified exports](evidence/part21/export-verification.json) · [Native Office layout](evidence/part21/native-layout-contact-sheet.png)
