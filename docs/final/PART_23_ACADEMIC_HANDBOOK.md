# ACTOVYN academic learning and demonstration handbook

The [model inventory](MODEL_INVENTORY.md) is the authoritative reference for distinguishing experimental locally fitted classifiers, local fine-tuned adapters and external pretrained models. The Part 18 and 19 adapter failures and Part 20 deterministic verification comparison are critical research findings. Do not present them as model activation.

## Source-oriented architecture

```mermaid
flowchart LR
  Browser["React workspace and VYN"] --> API["FastAPI loopback"]
  API --> Worker["Knowledge worker"]
  Worker --> OCR["Tesseract subprocess"]
  Worker --> Store["SQLite sources, chunks, jobs, page reports"]
  API --> Retrieve["Scoped FTS5 and optional embeddings"]
  Retrieve --> Store
  Retrieve --> Model["Pinned local Ollama"]
  API --> Plan["Registered workflow and bound plan"]
  Plan --> Approval["Exact human approval"]
  Approval --> Write["Scoped local write and read-back"]
  Write --> Store
```

```mermaid
erDiagram
  collections ||--o{ sources : scopes
  sources ||--o{ chunks : contains
  sources ||--o{ jobs : processes
  sources ||--o| document_page_reports : records
```

- [Knowledge retrieval and evidence](../architecture/KNOWLEDGE_ARCHITECTURE.md)
- [AIR routing](../architecture/ML_ROUTER.md) and [model registry](../architecture/MODEL_REGISTRY.md)
- [Agent execution](../architecture/AGENT_ENGINE.md) and [approval workflow](../architecture/AGENT_WORKFLOWS.md)
- [MeetingFlow](../architecture/MEETINGFLOW_ARCHITECTURE.md) and [ScreenCoach](../architecture/SCREENCOACH_ARCHITECTURE.md)
- [Artifact Studio](../architecture/ARTIFACT_STUDIO.md) and [Teach Once](../architecture/TEACH_ONCE.md)
- [VYN renderer and motion](../development/PART_22_MOTION_SYSTEM.md)

## Demonstration and installation

Follow the root [README](../../README.md) for installation and launch, then use the isolated synthetic demo. Before recording, verify provider readiness. Show a document answer and inspect its actual citation, show unsupported-question abstention, review an audio transcript, and approve an exact local draft before showing read-back. Then demonstrate OCR frame selection, artifact export, template replay and live research diagnostics. Record failures with their actual status. The prior video remains available under [video demonstration](VIDEO_DEMONSTRATION.md).

## Viva preparation

Explain why OCR lock contention was observable, why the original incident remains uncertain, and how the bounded wait and error classification work. Explain how combined line geometry preserves provenance. Discuss why the local adapters were not activated, why AVE remains experimental, and why independent human annotations and physical acceptance remain open. See [viva guide](VIVA_GUIDE.md) and [Part 23 reliability](../development/PART_23_RELIABILITY.md).
