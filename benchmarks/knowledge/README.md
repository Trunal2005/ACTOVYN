# Synthetic knowledge evaluation

The development and held-out cases use disjoint synthetic source families. Hit@k counts answerable questions with at least one expected source in the first k passages. Recall@5 measures the share of expected sources retrieved in the first five passages. MRR@5 uses the first expected source's rank, and nDCG@5 rewards placing distinct expected sources early. Repeated chunks occupy ranks and can contribute relevance once per source. The harness compares keyword, semantic and hybrid retrieval. Optional model answering checks reference agreement, requested literal values, specified statuses, and expected abstention. The small synthetic sample provides an initial feasibility measurement.

Start ACTOVYN locally using the project README, then run from the root.

```powershell
backend/.venv/Scripts/python.exe benchmarks/knowledge/run.py --split development --answers hybrid
backend/.venv/Scripts/python.exe benchmarks/knowledge/run.py --split held-out --answers hybrid
backend/.venv/Scripts/python.exe benchmarks/knowledge/run.py --split fresh --answers hybrid keyword semantic
backend/.venv/Scripts/python.exe benchmarks/knowledge/scripts/measure_runtime.py
backend/.venv/Scripts/python.exe benchmarks/knowledge/scripts/check_restart.py
backend/.venv/Scripts/python.exe benchmarks/knowledge/scripts/summarize.py
```

Each run creates and removes its own collection. It writes case results and stage timings to `test-output/part-03/benchmarks`. Running the same split again overwrites its latest JSON file.
