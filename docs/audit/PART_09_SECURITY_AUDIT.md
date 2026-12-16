# Part 09 security audit

| Boundary | Verified behavior | Residual risk |
| --- | --- | --- |
| Artifact isolation | Each saved item, citation, revision, download and preview uses collection scope. Save validates evidence IDs against current persisted excerpts. Source text stays untrusted. | Local OS processes with access to the private database can read it. |
| File production | Typed bounded content, server-generated filenames, saved revision selection, parser validation, digest metadata and local download. Workbook strings beginning with a formula marker stay strings. Markdown HTML is escaped. PDF previews render with the existing local PDF engine. | Downstream editors can change file contents and reinterpret copied text. |
| Template replay | Only completed validated runs seed templates. A contract fingerprint gates replay. Binding is validated by the current engine. Idempotency is tied to a fresh request and approval to the exact new payload. | Execution remains limited to the existing local trust model and registered workflows. |
| Git bundle | Bounded upload, disposable bare repository, no checkout, no repository config or hooks, local Git executable, no external diff or text conversion. Sensitive content is suppressed. | Git remains a native parser. Review installed Git security updates before accepting an untrusted bundle. |
| Public GitHub | Optional explicit read, fixed API host, public status checked, redirects disabled, bounded results, safe presentation and per-repository cache. | Unauthenticated limits apply. Third-party text and incomplete public patches require caution in interpretation. |
| Local service | Browser verification intercepted and blocked non-loopback HTTP. Model inference used the cloud-disabled loopback service. | Local permissions and browser sharing controls still apply. |

Test fixtures used synthetic internal data. The approval ledger measured zero unauthorized writes, one authorized write, and zero duplicate writes in the targeted scenario.
