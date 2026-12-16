# Meeting evidence

A transcript citation carries the collection, meeting ID, transcript version, evidence ID, transcript line, literal quote and start/end offsets when known. Transcript imports preserve original text and recognize bracketed timestamps and speaker labels in the supported text syntax. The app never creates synthetic timestamps or speaker labels.

The local model sees bounded groups of stored passages. Returned selections are accepted only if the reference and normalized quote match. A sentence-level check also identifies explicit commitments, decisions, proposals and blockers missed by model classification. Explicit language is required for confirmed decisions. Ambiguous agreements are treated as proposals. Evidence must contain a stated actor and deadline in a recognized form before those fields are populated. An edited owner or deadline is a user review. Exact calendar dates written as `YYYY-MM-DD` can be normalized; relative dates remain as stated. ASR and quote integrity are separate, so a valid quote can still contain a transcription error.

An approved action can link a proved snapshot path or validated symbol. The local draft includes the snapshot source line and quoted meeting evidence. It can be edited and copied.
