# ACTOVYN agent evaluation

The 12 development instructions and 30 frozen instructions contain original English and Hinglish text. Labels are provisional and were specified before the frozen run. The routing scorer checks exact intent against those labels. It makes no writes and uses no imported content.

```powershell
backend/.venv/Scripts/python.exe benchmarks/agent/scripts/evaluate.py --split frozen --output test-output/part-06b/frozen-routing.json
python frontend/tests/part_06b_browser.py
```

The Chromium suite imports controlled fixtures and compares a direct and a model-assisted impact workflow on the same immutable source snapshot. Backend tests separately check scope, duplicate symbols, exact batch revision, pre-confirmation write protection, and persisted memory provenance.

Future routing records can retain a synthetic case ID, independent label, chosen workflow, expected scope and outcome, model digest, route, call count, tool timings, clarification, approval decision, and actual verification status. Any production sampling needs consent and removal of user text, source excerpts and record identifiers. Routing decisions are observations, not training labels.

Part 07A treats the earlier development and regression prompts as development material. The separate 48-row held-out set and local scorer compare raw Qwen labels to the capability-routing API. The scorer freezes input and configuration hashes, writes every observation, and refuses to overwrite the prior frozen result. Labels remain provisional.

```powershell
backend/.venv/Scripts/python.exe benchmarks/agent/scripts/evaluate_07a.py
```
