# AVE research model and dataset cards

AVE is an experimental 15-input, 16-hidden-unit tanh neural verifier with three output classes. Supported means the supplied evidence establishes the candidate claim. Contradicted means an explicit incompatible claim or negation. Insufficient means neither established nor explicitly contradicted. The SQuAD cohort contains supported and insufficient labels, including provisional same-paragraph alternative candidates. It is not an official SQuAD question-answering score. The ACTOVYN-specific cohort uses authored numeric, polarity and event distinctions. Domain groups are split before training; shared synthetic structures limit the conclusions. Independent review is pending. The numerical JSON artifact is validated with its SHA-256, tensor shapes and finite values. Ordinary runtime uses only the Python standard-library predictor.

The model accompanies a read-only, narrow research measurement and ownership-link experiment using actual SQLite retrieval. The trained verifier has no authority over execution, approvals or collection binding. It performed worse than the improved deterministic approach on the authored execution cohort and stays diagnostic-only.

## Reproduction

Official SQuAD v2.0 files are downloaded separately into ignored `test-output/part-20/` storage. Verify hashes in `dataset-manifest.json`. No external excerpts are committed. Run from the canonical checkout using the existing app and scikit-learn environments.

```powershell
../../../backend/.venv/Scripts/python.exe ml/part20/train.py ../../part-20
../../../backend/.venv/Scripts/python.exe ml/part20/evaluate.py ../../part-20/dataset.json
backend/.venv/Scripts/python.exe ml/part20/benchmark.py
../../../backend/.venv/Scripts/python.exe ml/part20/provider_probe.py ../../part-20/dataset.json
```

The 56-case blind review package is `blind-review.json`. Send reviewers that file alone and ask them to record `id`, `label` (supported, contradicted or insufficient), rationale, and confidence. Keep `review-key.json` separate. Ask at least two reviewers to annotate independently, resolve differences in a discussion with a third reviewer if needed, and record original annotations plus adjudicated labels. Do not report agreement before receiving real annotations. The package uses only original synthetic text.

Once actual independent JSON arrays are returned, run `python ml/part20/score_review.py reviewer-a.json reviewer-b.json` to report agreement, Cohen's kappa, provisional-key agreement, and disagreement IDs.

[Dataset provenance and research](../../docs/research/PART_20_RESEARCH.md) · [Measured acceptance](../../docs/development/PART_20_PROGRESS.md)
