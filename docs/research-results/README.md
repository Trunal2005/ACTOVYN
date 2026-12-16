# Research evidence

These JSON files publish aggregate results from synthetic cohorts. Raw store IDs, source records, local paths, operational logs and predictions tied to workspace records stay outside the repository.

| Measure | Outcome |
| --- | --- |
| [Part 12 assisted baseline](part12/assisted-execution-results.json) | Hybrid 17/21, assisted 19/21, with one lost hybrid success. |
| [Part 13 regression replay](regression/assisted-execution-results.json) | Hybrid 18/21, assisted 21/21. Paired p95 overhead 1246.01 ms. |
| [Part 13 fresh provisional cohort](fresh/assisted-execution-results.json) | Hybrid 12/14, assisted 14/14. Paired p95 overhead 1499.32 ms. |
| [Retained planner operation labels](part13/planner-evaluation.json) | 15/16, with a separate historical comparator. |
| [Fresh scoped read contracts](part13-contracts/planner-evaluation.json) | 14/14 compiled contracts. This check verifies server-owned fields and steps. |
| [Agent effects](part13/write-ledger.json) | Four authorized consumptions, zero unauthorized writes and duplicate consumptions. |

The two Part 13 assisted cohorts had zero lost reads and unauthorized effects. Labels are provisional, and independent review is pending. The executable default remains hybrid. Latency observations are paired values from the original Windows workstation and depend on workload and provider state.

[Run the benchmarks](../../ml/README.md#part-13) · [Frozen activation gate](../../benchmarks/part12/activation-gate.json) · [Data card](../../ml/datasets/DATASET_CARD.md)
