# Part 13 progress

| Checkpoint | What ran and what changed | Evidence and remaining work |
| --- | --- | --- |
| 13A audit | Inspected existing source, startup, stores, UI and frozen Part 12 inputs. Started the local model service and captured 15 production baseline routes. Replayed the exact Case 8 and 12 requests. | Baseline HTTP and model trace (local run evidence) · Screenshots (local run evidence) |
| 13B reliability | Preserve an already verified hybrid read; apply AIR v2 only to eligible unresolved reads. Recognize a narrow Hindi document request and expose typed request, binding, denial and clarification errors. Ran both matched cohorts and retained planner regression. | Part 12 replay (local run evidence) · Fresh cohort (local run evidence) · Planner (local run evidence) · Effects (local run evidence) |
| 13C UI | Improved source selector grouping and typography, repository local and optional public import controls, MeetingFlow loading, Teach Once empty-state handoff, Artifact Studio save requirements, and VYN guide placement during scrolling. | After captures (local run evidence) · Narrow layouts (local run evidence) |
| 13D workflows | Exercised six registered workflows, template approval, export downloads, cached Git bundle import, native OCR and native speech with synthetic inputs. Browser navigation, reflow, keyboard activation and error paths ran from the built frontend. | Production browser (local run evidence) · Workflow and exports (local run evidence) · Media (local run evidence) |
| 13E release and recovery | Added one-origin production serving, safe owned-process startup and shutdown, SQLite snapshot backup and fresh-directory restore with managed original validation. | [User guide](../final/USER_GUIDE.md) · See final acceptance for the scope of recovery checks. |
| 13F demonstration | Generated a report, editable workbook and eight-slide presentation from measured data. Added an explicitly separate demo and viva guide. | Export checks (local run evidence) · [Demo](../final/DEMO.md) · [Viva](../final/VIVA_GUIDE.md) |
| 13G product acceptance | Frontend production build and backend regression ran. Independent labels, native Windows interaction, assistive technology and Office layout checks remain open. | [Acceptance](../final/ACCEPTANCE.md) · [Manual checks](../final/MANUAL_ACCEPTANCE.md) |

## Assisted routing defects and decisions

Case 8 reached the existing hybrid document decision with zero inference calls. The old assisted cue required a verb such as “summarize” and rejected “summary do” before hybrid was evaluated. Case 12 matched the assisted shape but had no hybrid candidate. AIR v2 scored the document operation at 0.7992 with margin 0.7320, below the verified 0.85 confidence threshold. The policy kept that threshold. The narrow Hindi document rule made the request eligible for the normal scoped hybrid path. Both measured read results now complete with selected document evidence.

The original conditional activation gate is unchanged. The replay recorded 18/21 hybrid and 21/21 assisted reads, three recoveries, zero losses and paired p95 overhead of 1246.01 ms. The separately frozen provisional 28-case cohort recorded 12/14 hybrid and 14/14 assisted reads, two recoveries, zero losses and 1499.32 ms paired p95 overhead. Both cohorts recorded zero unauthorized assisted runs and zero database effect changes. Independent review remains open, so hybrid stays the production default.

The retained planner score is 15/16 for operation selection with five local model calls. All 14 fresh scoped read cases matched their expected workflow, fields, server-owned steps, constraints and lack of approval requirement. The 14 model responses supplied valid expected labels for these cases. The local planner model emits a label, so raw tool-argument accuracy is inapplicable. Fresh contract checks (local run evidence)

The first replay lost its indexing fixture during a development reload. The store recovered with the job marked interrupted. The replay then used a new fixture after reload finished. The first responsive production suite polled the isolated API originating from its reused helper. The corrected suite polls the production instance and passed. 

The first production stop correctly left the process alone when a PowerShell JSON timestamp conversion made the receipt comparison fail. The launcher now stores UTC ticks. A verified retry stopped that owned backend, started the restored copy, read back the exact revision and PDF, and started the normal production workspace.

## Reproduction

Run the browser and benchmark entry points with the existing pinned local models. Use separate, disposable stores. The replay harness expects an isolated backend at port 8001 with `ACTOVYN_KNOWLEDGE_DIR` set to the absolute `test-output/part-13/isolated-knowledge` path. The browser suite expects the built production app at port 8000 with a separate synthetic store and `ACTOVYN_CHROMIUM` set to the installed Chromium-based browser executable.

```powershell
backend/.venv/Scripts/python.exe benchmarks/part13/replay.py regression
backend/.venv/Scripts/python.exe benchmarks/part13/replay.py fresh
backend/.venv/Scripts/python.exe benchmarks/part13/planner_acceptance.py
python frontend/tests/part_13_production.py responsive
python frontend/tests/part_13_production.py workflows
python frontend/tests/part_13_production.py media
```

Official references used for these decisions cover bounded structured model output, execution evaluation, untrusted model input, backup consistency, keyboard reflow and browser acceptance. [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs) · [Scoped execution outcomes](https://arxiv.org/abs/2406.12045) · [OWASP instruction handling](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) · [SQLite Backup API](https://www.sqlite.org/backup.html) · [WCAG reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow) · [Playwright best practices](https://playwright.dev/docs/best-practices)

## Zero-Cost Compliance Report

No dependencies, tools, services, fonts, runtime assets, model weights or hardware were added. Part 13 reused the existing Python standard library, FastAPI, Uvicorn, SQLite, Vite, Playwright, exports and verified local providers. No billing, payment information, paid APIs, licensed purchases or mandatory cloud service was used. Actual additional expenditure and mandatory additional runtime cost were both **₹0**. LLM fine-tuning and new model provisioning remain deferred. [Policy](../../ZERO_COST_POLICY.md) · [Existing license inventory](../../THIRD_PARTY_NOTICES.md)
