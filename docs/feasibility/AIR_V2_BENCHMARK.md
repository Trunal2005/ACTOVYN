# AIR v2 benchmark

Naive Bayes with word TF-IDF was selected by the frozen development rule. All five candidates tied on development macro F1 and single-draft recall. On the 63 new test prompts, AIR v2 scored 57/63 and macro F1 0.901, and AIR v1 scored 57/63 and macro F1 0.899. Single-draft recall rose from 3/7 to 7/7. The character logistic regression alternative reached 60/63 on the frozen test; this result did not change the earlier selection. The v2 artifact is 140,086 bytes. Median runtime was 0.102 ms, with p95 0.234 ms in the parity run.

The v2 confidence threshold was 0.85 and margin 0.25. The threshold accepted 47/63, with one observed error. Classification scores can be highly confident and wrong. Exact split and language measurements are in the retained comparison record.

The conservative read-only counterfactual improved grouped operational routes from 48/63 to 53/63, with no lost correct routes and no new read hints on unsupported cases. The existing baseline used zero Qwen calls. The incremental p95 of the in-process counterfactual was about 0.147 ms. A controlled assisted product path and a matched end-to-end assisted execution benchmark were absent, so hybrid remains the default and AIR v2 is shadow-only.

Comparison (local run evidence) · Calibration (local run evidence) · Activation (local run evidence)
