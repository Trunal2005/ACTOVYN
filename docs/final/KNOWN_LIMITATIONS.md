# Known limitations

- Independent human annotation and real-user usability tests remain open, with zero participating independent reviewers in Part 21.
- The 80-case AVE replay reproduced 10 incorrect learned refusals; the deterministic research reader retained 80/80. These are frozen authored cases; no deployment superiority claim follows.
- The public scanned PDF was indexed but the actual answer was refused. Six other formats correctly answered the same underlying question. Broader OCR documents, cross-document reasoning and naturally varied real-world questions require further evaluation.
- Explicit telephone-number grounding was corrected. The application still relies on bounded extractive evidence rules and the optional pinned Qwen model; a verified excerpt alone cannot establish general entailment.
- Part 18 and 19 language adapter planning results failed their promotion gates. No additional model or language adapter was trained for Part 21.
- Physical microphone, native screen picker, toolbar zoom and Windows Narrator require actual user participation. Uploaded synthetic files exercised local speech and OCR; they do not establish natural Hindi/Hinglish or physical capture reliability.
- Existing desktop Office rendered a short synthetic table-based artifact; long documents, complex charts and editing were not comprehensively evaluated.
- Fresh-checkout setup ran on the existing Windows workstation with cached packages and pre-provisioned optional providers. Clean-machine and other operating systems remain unverified.
- The representative accessibility and security audits do not certify WCAG 2.2 or ASVS conformance. The existing large VYN renderer build warning remains.
