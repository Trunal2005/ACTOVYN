# Part 04 implementation record

Recovery point `test-output/part-04/before/source-recovery.zip`. The workspace has no Git metadata. Git for Windows 2.54.0, Python 3.13.5, Node 26.13.1 and npm 11.20.0 were detected. Source files, the lockfiles and previous benchmark outputs were inspected.

| Milestone | Status and implementation |
| --- | --- |
| A · Reliability | Added common factual evidence requirements, automatic retrieval routing and per-case benchmark checkpoints. Historical raw results remain in Part 03. |
| B · Snapshots | Added browser-selected source folders, tightly scoped public GitHub retrieval, and immutable copies in schema version 4. No checkout is created or executed. |
| C · Analysis | Python AST symbols, Python import resolution with source lines, exact symbol lookup and scoped FTS are implemented. Text for other supported extensions is searchable. |
| D · Questions | Repository requests reuse the existing local Qwen and exact-quote checks. Scope includes repository and explicit snapshot. |
| E · Interfaces | GitHub Intelligence, Architecture Analyzer and explicit workspace repository context use the real APIs. VYN consumes real repository indexing activity. |
| F · Verification | Offline Chromium, synthetic search and graph metrics, the public GitHub check, isolated HTTP persistence and frozen reliability benchmarks ran. See the test report for coverage and gaps. |

[Research and dependency decisions](../research/PART_04_RESEARCH.md)

## Verification and handoff

Started the existing `scripts/dev/start.ps1` services on loopback because all three were initially stopped. Dedicated Ollama remains on 11435. The online test used only the unauthenticated GitHub API. Ran `pytest -q`, `npm --prefix frontend run test`, `npm --prefix frontend run build`, `frontend/tests/part_04_browser.py`, `benchmarks/repositories/run.py`, `benchmarks.repositories.restart` and the checkpointed knowledge harness. A restart regression detected source whitespace stripping, which was corrected and retested successfully. Screenshot and benchmark outputs are under `test-output/part-04`.

Remaining work is detailed in [known issues](../../KNOWN_ISSUES.md). The next implementation task within Part 04 is verified JavaScript and TypeScript parsing, followed by incremental snapshot indexing and detailed development-history analysis. [Acceptance test log](../../TEST_REPORT.md)
