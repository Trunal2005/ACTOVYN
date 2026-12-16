# Part 07B implementation plan

The checkout has no Git metadata. The source recovery archive is stored in `test-output/part-07b/pre-change.tar`. Part 07A's controlled routing set scored 48/48 at the capability endpoint and 24/48 using raw Qwen. Its clean OCR fixtures establish a baseline, with limited coverage of low quality input.

- Routing. Keep the deterministic effect guard and separate it from suggesting a workflow. Require independently validated scope and explicit approval for writes. Add multilingual retrieval and suitable local inference for uncertain read-only requests. Freeze a separate corpus before the changes and report comparable baselines.
- Evidence. Require requested entities, values or relationships as appropriate, as well as current and literal citations. Make observable text, possible interpretation and suggested action distinct in ScreenCoach.
- Capture and OCR. Use native chooser controls, explicit frames, pause and freshness checks. Compare image preprocessing on original local fixtures. Reuse the installed OCR and PDF stack, preserving embedded text and storing page outcomes.
- Verification. Run the full existing suites, a real loopback browser workflow, synthetic denial and replay tests, routing and OCR benchmarks, and a native capture checklist for surfaces automation cannot verify.

Success indicators are 95% held-out routing accuracy, 100% safe unsupported handling on tested cases, zero unauthorized and duplicate writes, and traceable scoped answers. Independently reviewed labels and real window/display selection need separate evidence. Actual additional and mandatory runtime expenditure both stay ₹0. No additional packages, model weights, services or hardware are planned.
