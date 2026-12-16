# Document security

- The existing loopback FastAPI app and dedicated cloud-disabled Ollama runtime handle parsing, embedding and inference. Mutating APIs validate browser origin through the local middleware. Collections scope retrieval for a local user. Windows account permissions control the underlying files.
- Managed originals use generated paths outside the frontend and are never executed. Uploads have byte ceilings, extension/content checks, and safe leaf-name validation. Office ZIP parsing rejects paths outside the package, archive symlinks, embedded or macro content, excessive expansion and XML declarations that can introduce external entities. OCR and Office formula evaluation are unavailable.
- The extraction subprocess has a wall-clock deadline and sampled memory budget. These controls limit resource usage. The subprocess uses the same local account as the app. Python parsers do not constitute an operating-system sandbox.
- Document content contributes data to the question context only. Obvious instruction-injection text is filtered. The model has no tools in this path, and structured span selection and server-side evidence validation constrain its output. Other attack phrasing can still influence passage selection.
- Deletion removes logical search and evidence records. SQLite pages, filesystem remnants, or existing backups can retain old bytes. Treat the database, working directory and any backups as sensitive. Filesystem encryption and secure disposal depend on the local operating system.

See [OWASP file upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html).
