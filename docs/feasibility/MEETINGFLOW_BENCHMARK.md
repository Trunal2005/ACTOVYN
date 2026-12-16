# Meeting extraction evaluation

The benchmark separately runs Qwen on an English reference transcript, on the measured ASR text for the same recording, and on new written meeting cases. Results are recorded per case in `test-output/part-05`. A first small set exposed missing actor and deadline fields and distinct decision sentences being merged into action citations. Those cases informed the development change and are exploratory. The updated frozen run uses different synthetic source statements.

Validation compares expected findings and checks their literal source. A perfect small fixture score does not establish broad reliability or complete semantic classification. The user still reviews generated findings before creating drafts. [Evaluation commands](../../benchmarks/meetings/README.md)

The new frozen written set met 5 of 5 checks across three meetings. Times were 3.594 s, 2.181 s and 3.672 s. For the English development fixture the corrected reference met both checks, while the raw Small ASR transcript met one of two because the owner name differed from the reference. This isolates a speech-path error from downstream extraction on clean text. No human claim-support review was run.
