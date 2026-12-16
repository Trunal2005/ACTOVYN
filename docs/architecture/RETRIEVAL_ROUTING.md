# Retrieval routing

The automatic route uses direct exact symbol lookup in repository search. It chooses keyword mode for identifiers, short questions and supported actor or monetary requirements. It chooses hybrid for explicit comparison language and semantic for longer non-specialized questions. Manual retrieval modes remain available on the knowledge pages and API. Missing vectors or an unavailable embedding provider fall back to keyword retrieval through the existing API.

The rules are deterministic and use no trained router. Ranked retrieval and sufficiency checks are distinct operations. English-oriented actor and travel-reimbursement requirements can reject unmatched entities, unassigned roles, unrelated time facts and monetary excerpts without reimbursement context. Broader meanings and implicit answers still depend on Qwen selecting an appropriate passage.
