# ACTOVYN Part 18 local training

This directory contains two separate research tracks. The evidence policy is a small numerical network for synthetic next-action diagnostics. The LoRA pilot is a supervised experiment on an externally pretrained language model. Neither authorizes actions. Production uses the existing hybrid route and pinned local providers.

## Datasets and evidence policy

[Trajectory dataset](../datasets/part18-trajectories.jsonl) · [Planning dataset](../datasets/part18-planning.jsonl) · [Numerical policy](policy-weights.json) · [Training manifest](policy-manifest.json) · [Paired read execution](paired-reads.json)

Run from the canonical project root with an interpreter that can import ACTOVYN's backend plus the existing NumPy and scikit-learn. The policy experiment was executed using NumPy 2.1.3 and scikit-learn 1.5.2 on Windows. On a fresh machine you can create a separate venv, install the existing backend lock, and provision the existing training requirements in that environment. The normal backend environment stays untouched.

```powershell
python ml/part18/fixtures.py
python ml/part18/train_policy.py
backend/.venv/Scripts/python.exe ml/part18/run_scoped_reads.py ml/part18/paired-reads.json
backend/.venv/Scripts/python.exe ml/part18/audit_policy.py
```

Grouping excludes scenario families from other splits. Variant wording and synthetic identities remain grouped. Test examples share author-defined patterns, so the evaluation does not establish robustness to arbitrary new tools, documents, languages or requests. Candidate IDs, expected actions and future outcomes never enter the numerical features. The paired read experiment sends eligible choices through the existing server-owned read workflow on a disposable database. The live diagnostic endpoint accepts only a shipped synthetic ID and cannot dispatch an action.

## Local language-model preflight and pilot

Run the training-only commands from a verified Windows x64 Python 3.13 installation. Replace output names if they exist. The checkpoint command is the only model download. Allow about 272 MB for the pinned checkpoint/tokenizer and 151 MB of compressed training wheels, plus local installation and outputs. The training script sets Hugging Face offline mode and uses fixed CPU limits and a runtime memory guard.

```powershell
$work = 'test-output/part-18'
python -m venv "$work/training"
$py = "$work/training/Scripts/python.exe"
& $py -m pip install --only-binary=:all: --require-hashes -r ml/part18/requirements-windows-cpu.lock
& $py -m pip check
python ml/part18/fetch_checkpoint.py "$work/checkpoint"
& $py ml/part18/train_adapter.py "$work/checkpoint" "$work/preflight" --preflight
& $py ml/part18/train_adapter.py "$work/checkpoint" "$work/pilot" --steps 84
```

After a successful evaluated pilot, publish local numerical tensors and receipts from the saved artifact, and compare a fixed matched subset with the existing cloud-disabled loopback Qwen provider.

```powershell
& $py ml/part18/publish_adapter.py "$work/pilot"
backend/.venv/Scripts/python.exe ml/part18/compare_qwen.py "$work/pilot/evaluation.json" "$work/qwen.json"
```

To rerun the held-out generation from saved tensors without retraining, pass `--saved-pilot test-output/part-18/pilot` to the trainer and use a new output directory.

The published adapter interchange form contains plain float32 numerical values for a custom rank-4 projection wrapper. Convert it back to SafeTensors with the same publisher's `--restore path.safetensors` option. The base checkpoint is separately downloaded from the Apache-2.0 upstream release, and its weights are frozen. The trainer checks the assistant target mask and sequence length, numerical changes, serialized reload, and restoration of base logits with the adapter disabled.

[Training dependencies and licenses](training-dependencies.json) · [Pinned CPU lock](requirements-windows-cpu.lock) · [Implementation and measured results](../../docs/development/PART_18_PROGRESS.md)

## Measured planning result

[Preflight receipt](adapter-preflight.json) · [Pilot receipt](adapter-training.json) · [Public numerical adapter](smollm2-lora-weights.json) · [Raw held-out comparisons](adapter-evaluation.json) · [Matched loopback Qwen](qwen-comparison.json)

The adapter learned to emit valid JSON on 30/36 held-out cases compared with 0/36 for the same base with the structured prompt. Exact proposals scored 0/36. The base checkpoint and adapter stay in research. See the acceptance report for the completed SQLite read experiment, which used the separate next-action model.
