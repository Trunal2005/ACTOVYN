# Part 21 security and privacy review

Representative application boundaries were executed through a disposable production server and the backend regression suite. This is a focused local verification motivated by [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/). No certification is asserted.

| Boundary | Observed outcome |
| --- | --- |
| Service binding | Production runner binds IPv4 loopback (`127.0.0.1`); isolated endpoint on port 8021 |
| Foreign Host | HTTP 400 |
| Foreign write Origin | HTTP 403; collection count unchanged |
| Cross-collection source read and search | HTTP 404 for both |
| Exact preview and persisted draft | Completed run; persisted text equals the exact approved title and description |
| Duplicate approval consumption | Three consumed synthetic approvals; zero duplicate run-step consumptions |
| Model artifact checksum, shape and finite value checks | Existing model-loading regressions and live AIR/AVE diagnostics |
| Experimental reader safety | Replayed 80 read-only scoped SQLite cases; ledger unchanged |
| Upload validation, traversal, unsupported effects, stale source checks, prompt injection, missing provider and cancellation | Backend regression exercised the existing boundaries; results limited to those test cases |
| Data isolation | Test instances used explicit disposable local storage; browser external-request filters recorded zero requests in the navigation/workflow suites |

Learned model outputs are diagnostic or eligible corroborating signals. The registered server-owned workflow and exact approval gate retain effect authority. No new shell tool, remote authority or autonomous publication feature was added. The document grounding fix changes a factual value filter only. Independent adversarial review remains pending.

[Actual boundary and persisted-effect receipt](evidence/part21/security.json)
