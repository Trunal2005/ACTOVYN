# Part 23 reliability

The earlier scanned-PDF provenance failure was intermittent. Its precise historical cause is unknown. A bounded new probe used a synthetic scanned PDF with the same text. Three isolated extractions succeeded (6008, 1251 and 1210 ms). Two simultaneous calls yielded one success (1325 ms) and one failure (103 ms). The failed result contained a generic failed page, no chunks and no useful error category.

The source uses an OS-level nonblocking file lock shared by OCR processes. A competing call immediately raises a specific busy error that the PDF extractor previously swallowed as a generic ValueError. PDF calls now wait at most two seconds, constrained by the per-call OCR budget. ScreenCoach preserves immediate busy feedback. Timeout, busy, cancellation and unavailable outcomes remain distinct in the typed API and UI. A complete extraction failure exposes the actual page warning and permits the existing reindex action. Optional rotation failure preserves available original evidence. The parser's overall deadline and limits are retained.

A separate examination of the exact historical SQuAD-derived scan found 10 persisted OCR line chunks. The question's subject, Normandy, occurs in one line and the country, France, starts the next line. Each line had its own box and the indexing logic deliberately rejected all boxed-line joins. This splits a sentence and its needed evidence. High-confidence geometrically adjacent lines from the same page, raster, language, rotation and profile now join within a bounded chunk, retaining individual boxes and a combined bounding rectangle with minimum confidence. Cross-page, out-of-column, low-confidence and sentence-ended boundaries are preserved. Existing answer validation remains in place. A source reindex is required for already indexed scanned documents.

Historical full answer success requires separate live retrieval and inference verification. Synthetic regressions cover the geometry and error classifications. The exact original historical test failure cannot be attributed definitively to the newly reproduced lock contention.

## Actual replay results

The post-change synthetic probe succeeded in all five calls. Isolated durations were 3279, 1554 and 1664 ms. Concurrent durations were 1383 and 2780 ms. Each preserved text, page 1, a bounding box and confidence 96.7. The initial five-second first-recognition allowance was then observed to expire on the larger historical public scan during an overlapping build. A targeted eight-second allowance succeeded on a subsequent attempt: 4918 ms OCR, one grouped chunk containing both subject and country and original line boxes. The total 24-second document budget, three-second rotation check and 32-second outer process limit were retained. This replay does not establish that the historical Part 22 failure came from the same timeout.

## Live answer acceptance

The actual browser uploaded and indexed the original scanned public passage. The historical question returned an answered result including France with one persisted citation, and the unsupported modern telephone-number question returned insufficient evidence with zero citations. The browser opened the citation inspector. The enlarged scope of general OCR and question reliability remains unproven.
