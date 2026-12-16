# ACTOVYN viva guide

| Question | Answer |
| --- | --- |
| What does ACTOVYN solve? | It turns locally held documents, transcripts, source snapshots and screen text into traceable answers, reusable workflows or reviewed local artifacts. |
| Why local-first? | Content and inference stay on the existing machine during ordinary use. The app works through loopback, with public GitHub import and refresh as explicit optional network operations. |
| What is agentic here? | The server executes a typed sequence of registered tools, verifies scope and persisted effects, and requires exact fresh approval before a write. Teach Once reuses a validated plan with new bindings. |
| Which models were trained? | ACTOVYN fitted supervised AIR v1 and AIR v2 intent classifiers. Qwen, Gemma, Qwen embeddings, Whisper, Silero and Tesseract language data are upstream models or data. No ACTOVYN LLM adapter was trained. |
| How does the classifier work? | TF-IDF weights tokens by local frequency and rarity across the corpus. Word features capture terms and phrases. Character features can help with spelling and inflection. AIR v2 uses a word Naive Bayes candidate selected on development data under agreed deployment constraints. |
| How was leakage addressed? | Related synthetic prompts were grouped by family across train, development, calibration and test splits. Part 13 replayed known failures separately from its frozen fresh scenarios. All Part 13 labels remain provisional. |
| What is macro F1? | Average the harmonic mean of precision and recall for each class with equal weight per class. Calibration aligns confidence with observed correctness. Abstention lets the classifier withhold an uncertain prediction. |
| Why keep hybrid as default? | Part 12 lost a Hinglish read. Part 13 recovered it and passed measured non-review gates in the recorded cohorts. The independent review condition is still open. AIR can corroborate an eligible unresolved read and has no write authority. |
| How does the planner work? | Deterministic rules and an advisory Qwen label limit workflow choice. The server validates selected records and compiles tool order. The retained 15/16 score measures operations only. |
| How are answers and writes verified? | RAG retrieves scoped passages and checks citations against persisted excerpts. A write uses an exact scoped preview and approval, commits with approval consumption, then reads the result back. |
| How are speech and OCR different? | Whisper decodes audio and produces transcript timing. Tesseract extracts text from pixels. ScreenCoach reasons over the current frame's extracted evidence. It does not interpret every visual relationship on the screen. |
| Why no LLM fine-tune? | Existing local models serve the documented scope. Hardware preflight did not establish a reliable training path, and the supervised router was sufficient for the controlled experiment. |
| What are the key limitations? | Small synthetic cohorts, outstanding independent labels, limited natural code-switched speech evidence, and open native environment checks. The system uses existing local tools and introduces no required paid or cloud service. |
