# ACTOVYN Part 19 model experiments

The research code runs on the two existing Windows Python environments. The production server loads the small verified neural ranking artifact using Python's standard library. Local adapter research uses the previously pinned CPU PyTorch and SmolLM2 files in the separate Part 18 environment. [Part 18 tool and checkpoint audit](../part18/README.md) · [Research methods](../../docs/research/PART_19_RESEARCH.md) · [Results and acceptance](../../docs/development/PART_19_PROGRESS.md)

## Dataset cards

- [Planning cases](../datasets/part19-planning.jsonl) include 760 synthetic English cases with 480 training, 120 development and 160 test rows. These cover registry-compatible operations, current or stale candidates, ambiguous and missing selections, unsupported external effects, and preview or no-write constraints. Each case's alternatives are ordered by a seeded shuffle. Group names and outer request forms are disjoint. The repeated authored recipes limit natural-language generalization. The reviewed registry contracts do not certify or execute simulated resources. The review generator emits a label-free test file for independent evaluation.
- [Evidence cases](../datasets/part19-evidence.jsonl) include 240 synthetic trajectories with 160 train, 20 development and 60 test cases. Real SQLite inserts supply variable-size candidate sets, current and stale versions, prose, tables, conflicting measurements, missing evidence, buried passages, misleading text, rejected statements and injection examples. The benchmark uses six measurement units and deterministic literal evidence, not open-ended entailment. The same authored decision profiles occur across partitions. No independent annotations were collected.

## Model cards

- **Part 19 candidate ranker** uses nine observable input features, a 12-unit tanh layer and a sigmoid candidate score. The fitted JSON arrays contain 133 parameters. Training uses supervised imitation of evidence-bearing candidates over recorded observations. The benchmark compares all methods inside the same read-only verifier with the same source scope and read budget. The Model Lab endpoint performs live ranking with supplied synthetic data. The production Action Agent has no learned read execution route for this model.
- **SmolLM2 compact protocol** uses the existing pinned rank-4 attention adapter topology and an equivalent four-field target, with raw and constrained inference measured individually. The artifact loader uses the pinned base revision, exact hash checks and Safetensors. Failed-fit local tensors stay under ignored research output. The optional command-line diagnostic runs actual local base and adapter inference on named synthetic cases and never starts a web process.

## Reproduction

Run from the canonical publication checkout. `backend/.venv` is the existing application environment. The closed-loop fitting command uses the existing Python environment with both scikit-learn and the app dependencies. Replace the research checkout paths if your checkout is elsewhere.

```powershell
$research = '../../part-19'
$checkpoint = '../../part-18/checkpoint'
$pilot = '../../part-18/pilot/smollm2-actovyn-lora.safetensors'
$training = '../../part-18/training/Scripts/python.exe'
python ml/part19/planning.py
backend/.venv/Scripts/python.exe ml/part19/planning_audit.py $research
backend/.venv/Scripts/python.exe ml/part19/audit_previous.py "$research/part18-failure-analysis.json"
../../../backend/.venv/Scripts/python.exe ml/part19/closed_loop.py $research --generate
backend/.venv/Scripts/python.exe ml/part19/embedding_comparison.py "$research/embedding-comparison.json"
backend/.venv/Scripts/python.exe ml/part19/qwen_probe.py "$research/qwen-probe.json"
& $training ml/part19/train.py $checkpoint $pilot "$research/compact"
& $training ml/part19/train.py $checkpoint $pilot "$research/spaced" --spaced
& $training ml/part19/live_adapter.py $checkpoint juniper-1-1-S "$research/live-adapter.json"
& $training ml/part19/live_adapter.py $checkpoint juniper-1-1-S "$research/live-tiny-adapter.json" --part19-artifact "$research/spaced/tiny-only.safetensors" --part19-receipt ml/part19/evidence/adapter-training-results.json
backend/.venv/Scripts/python.exe ml/part19/challenge.py "$research/prose-challenge.json" ml/part19
```

The embedding and Qwen runs require the existing verified, cloud-disabled ACTOVYN service on port 11435. Their work uses authored synthetic data. Adapter training runs offline and will exit with a failed gate if the tiny fit falls below 11/12 exact plans. Historical weights and receipts remain in `ml/part18`.
