# Audio and meeting privacy

- Microphone access begins only after a user action. Recording stops explicitly, on the configured limit, or when the component unmounts. Saving the meeting is a separate action.
- Imports stream to a bounded in-memory upload and validate WAV input before persistence. The service uses a generated meeting ID and never derives a local filesystem path from a user filename. Model inference uses a temporary managed directory and fixed arguments. The private database is outside frontend assets.
- All audio reads, transcript revisions, action reviews and queries require an explicit collection. Scoped audio range responses use `no-store`. The service is bound to loopback and writes use the existing origin checks.
- Voices and transcripts remain local. No external issue, calendar entry or email is created. Instruction-like source passages are filtered for Qwen and model selection has no execution privileges.
- Deleting a meeting removes recorded media, transcript versions, search evidence and attached findings in a database transaction. It does not edit imported repositories. SQLite pages and backups may retain deleted bytes. Filesystem protections remain the user's responsibility.
