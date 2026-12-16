# Repository and reliability evaluation

Run against the existing ACTOVYN loopback services.

```powershell
backend/.venv/Scripts/python.exe benchmarks/repositories/run.py
backend/.venv/Scripts/python.exe -m benchmarks.repositories.restart
backend/.venv/Scripts/python.exe benchmarks/knowledge/run.py --split part04-frozen --answers auto hybrid
python frontend/tests/part_04_browser.py
```

The repository benchmark uses original synthetic files and removes its managed snapshots on completion. To separately verify authorized public connectivity, pass `--public https://github.com/octocat/Spoon-Knife`. The reliability runner uses UTF-8 and saves each completed case to a unique output file in `test-output/part-04/benchmarks`. Incomplete checkpoints are preserved. A later run starts a new evaluation. Ranking metrics exclude unanswerable questions. Benchmark cases are provisional and require human claim-support review.
