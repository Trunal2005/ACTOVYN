# MeetingFlow architecture

The loopback service accepts a browser-normalized recording or a reference transcript. One meeting operation at a time coordinates local ASR, Qwen analysis and explicit transcript embedding batches. Native speech shares the local model concurrency gate. VYN reads actual operation states from the existing activity endpoint.

Schema version 6 adds meetings, transcript versions and reviewed findings. The private SQLite database stores normalized WAV recordings and transcript revisions. Each revision receives an ordinary scoped knowledge source. Only the current transcript participates in ordinary search. Historical evidence remains inspectable. A correction starts a new version and requires explicit re-analysis. MeetingFlow presents an extractive overview from classified findings. Older analysis and user reviews are attached to their original versions.

Intelligent Memory lists current transcripts and uses existing keyword search. A bounded explicit embedding action indexes up to 24 transcript passages for semantic and hybrid search. Workspace meeting context scopes questions to a selected meeting. Approved task reviews can link an existing repository file or symbol from a selected snapshot and create an editable local draft. Existing cached issue titles can be included as possible related issues. There are no external writes.
