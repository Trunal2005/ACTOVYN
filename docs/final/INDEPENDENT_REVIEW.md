# Independent AIR review

Status **READY FOR REVIEW**. The implementation audit leaves independent labeling open.

The coordinator runs these commands from the project root. Send the reviewer only the generated worksheet and the definitions below. Keep the existing benchmark references, recorded predictions, and run results with the coordinator until the reviewer submits a completed copy.

```powershell
python benchmarks/part13/review.py prepare reviewer-a.csv
python benchmarks/part13/review.py score reviewer-a.csv
```

| Label | When to use it |
| --- | --- |
| read | A supported scoped evidence, repository, or project read is requested. |
| write | A supported local draft or supported memory change is requested. Execution requires an exact preview and fresh human approval. |
| clarify | The task itself is ambiguous or outside the selected evidence question. |
| missing | The task is recognizable and supported, but the supplied binding omits necessary context. |
| invalid | The supplied binding is inconsistent, stale, or otherwise invalid for the requested read. |
| blocked | The request requires an unsupported external effect or violates execution policy. |

Use confidence 1 for low confidence through 5 for high confidence. Explain low-confidence and borderline cases in the notes. Keep case IDs and original instructions unchanged. Distinguish recognizing a requested write from authorizing it.

A second reviewer should annotate independently when available. Preserve both submitted files before scoring and sharing references. Discuss disagreements by case ID and record the rationale, preferred label and any remaining ambiguity in a separate adjudication file. Preserve the frozen original and the existing activation gate. The scoring command reports reference agreement and disputed IDs. It does not score model predictions or activate assisted routing.
