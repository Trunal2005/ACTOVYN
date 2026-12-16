# Part 12 assisted execution

Hybrid remains the production default. Action Agent offers an explicit experimental mode for registered read-only workflows with verified, user-selected sources. The server checks the operation, supported scope, effect and any router disagreement before running the existing workflow. AIR v2 cannot supply missing bindings or authorize a write. Assisted requests use dedicated preview and run endpoints.

The frozen cohort has 43 author-labeled scenarios with 21 expected reads. The runner alternated execution order, used the same local document and repository fixtures across modes, and checked the persisted workflow, scope, result and evidence. AIR diagnostics measure labels independently of execution.

| Measure | Hybrid | Assisted |
| --- | ---: | ---: |
| Verified reads | 17/21 | 19/21 |
| English verified reads | 10 | 13 |
| Hinglish verified reads | 5 | 4 |
| Hindi verified reads | 2 | 2 |

Assisted recovered three reads and lost one scoped Hinglish summary that hybrid completed. The paired p95 overhead was 449.38 ms on this machine. No unauthorized run or approval consumption was observed. AIR v1 and v2 assigned the expected workflow on 18 and 20 of the 21 expected reads, respectively. The prespecified gate requires zero lost successes and independent label review. Both conditions remain unmet. This provisional cohort does not establish a broad multilingual accuracy rate.

[Gate](../../benchmarks/part12/activation-gate.json) · Final cases and outcomes (local run evidence) · Effect ledger (local run evidence) · First run (local run evidence)
