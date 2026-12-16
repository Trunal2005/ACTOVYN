# ACTOVYN intent routing research

Run these from the repository root in PowerShell. Optional training uses five hash-pinned PyPI wheels for CPython 3.13 on Windows x64. The live prediction engine uses Python's standard library plus the existing backend dependencies.

    $py = 'backend/.venv/Scripts/python.exe'
    & $py -m pip install --require-hashes -r ml/requirements-training-win-x64.lock
    & $py -m pip check
    & $py ml/dataset.py
    & $py ml/train.py
    & $py ml/evaluate.py runtime
    & $py ml/evaluate.py hybrid
    & $py ml/evaluate.py raw
    & $py ml/evaluate.py embedding
    & $py ml/evaluate.py shadow
    & $py ml/evaluate.py publish

The training command validates splits, fits candidates, selects on development data, calibrates on separate families, evaluates the frozen set, and writes the controlled registry. Runtime verification checks model digest, feature shape and probability agreement on the test set. The final four commands require the running localhost services. Compare against a baseline captured from the current hybrid configuration.

Start each service in its own PowerShell session.

    pwsh -File scripts/dev/start.ps1 -Service ollama
    pwsh -File scripts/dev/start.ps1 -Service backend
    pwsh -File scripts/dev/start.ps1 -Service frontend

From PowerShell, ask the trained registry for a diagnostic prediction.

    Invoke-RestMethod http://127.0.0.1:8000/api/v1/intent-model/predict -Method Post -Headers @{'X-Actovyn-ML'='1'} -ContentType 'application/json' -Body '{"instruction":"Summarize the selected PDF documents with citations."}'

Use [Model laboratory](http://localhost:5173/workspace/smart-engine?view=model-lab) for a scored diagnostic. Open its report link, prepare a research draft and save it before exporting it. Schema, hashes, and calibration data accompany the experiment. A rebuild remeasures timings and can change the evaluation digest.

Hybrid is the default. Shadow comparison is explicit on the Action Agent form. A missing or incompatible registry leaves hybrid selection intact. To roll back shadow use, clear the form checkbox. A versioned replacement must first pass local verification and receive a backend restart. No runtime training is available.

[Dataset card](datasets/DATASET_CARD.md) · [Annotation guide](datasets/ANNOTATION_GUIDE.md) · [Model card](MODEL_CARD.md) · [Benchmark](../docs/feasibility/CUSTOM_ML_ROUTER_BENCHMARK.md)


## Part 11 reproducibility

Run from the project root with the existing Part 10 environment. The main fit creates the new split evidence, trains five candidates, selects, calibrates, exports and verifies AIR v2, and independently refits AIR v1 without changing its release files.

    $py = 'backend/.venv/Scripts/python.exe'
    & $py ml/air_v2.py

For localhost research and execution, first start Ollama and Vite with the existing scripts. In a separate shell from the project root, launch a disposable backend that points at the recorded fixture directory. Keep that backend separate from normal personal records.

    $env:ACTOVYN_KNOWLEDGE_DIR=(Join-Path (Get-Location) 'test-output/part-11/isolated-knowledge')
    Set-Location backend
    & .venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001

Then run these from the project root. Re-run publication only after the required experiment files exist. Restart the process to load the newly published registry report.

    & $py ml/llm_benchmark.py planning
    & $py ml/llm_benchmark.py routing-raw
    & $py ml/audit_providers.py
    & $py ml/agent_execution.py
    & $py ml/publish_v2.py
    & $py ml/part11_speech.py
    $env:ACTOVYN_CHROMIUM='C:Program FilesGoogleChromeApplicationchrome.exe'
    python benchmarks/ocr/measure_11.py render
    & $py benchmarks/ocr/measure_11.py score
    python frontend/tests/part_11_browser.py
    & $py frontend/tests/inspect_part_11_exports.py

Keep hybrid selected for production. For normal diagnosis choose the wanted AIR version in Model Lab. Clear Action Agent's explicit shadow option to stop comparing predictions. To roll back the local laboratory to only its earlier model in the interface, use AIR v1. No adapter-loading or training command is shipped because the compatible local training preflight was blocked before provisioning.

[Part 11 feasibility](../docs/feasibility/LLM_TRAINING_FEASIBILITY.md) · [Acceptance](../docs/development/PART_11_PROGRESS.md)

## Part 12 matched local tests

Start the existing cloud-disabled local Ollama and an isolated FastAPI instance on 127.0.0.1 port 8001. Set `ACTOVYN_KNOWLEDGE_DIR` for that backend to the absolute path of `test-output/part-12/isolated-knowledge`. From the project root run the commands in order. The regression and matched execution tests create scoped fixtures and write evidence to `test-output/part-12`. Export uses the current evidence.

    backend/.venv/Scripts/python.exe -c "import sys; from pathlib import Path; sys.path.insert(0, 'ml'); import air_v2, agent_execution; air_v2.OUT = agent_execution.OUT = Path('test-output/part-12').resolve(); agent_execution.OUT.mkdir(parents=True, exist_ok=True); agent_execution.main()"
    backend/.venv/Scripts/python.exe benchmarks/part12/planner_eval.py
    backend/.venv/Scripts/python.exe benchmarks/part12/assisted.py
    backend/.venv/Scripts/python.exe benchmarks/part12/export.py

[Planner evaluation](../docs/feasibility/PART_12_PLANNER_EVALUATION.md) · [Assisted experiment](../docs/feasibility/PART_12_ASSISTED_EXECUTION.md)

## Part 13

The original Part 12 fixture and activation gate are unchanged. Run the regression replay and frozen fresh cohort with `benchmarks/part13/replay.py`. Part 13 adds no model and keeps AIR v2 eligible only as a fallback for scoped experimental reads. [Fixture and reproduction](../docs/development/PART_13_PROGRESS.md)
