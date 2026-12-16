# Part 10 research methodology

The author grouped original synthetic prompts by paraphrase family, wrote distinct partitions and froze them before model fitting. The validator checks normalized equality, family intersection and cross-split token-set similarity. The 54 frozen examples and labels were withheld from fitting, selection and threshold calibration. Historical fixtures remain evaluation references only.

The training code fixes a seed and one CPU thread. It chooses the highest development macro F1, then accuracy, then declared candidate order. Word-only, character-only and combined logistic regression form the feature ablation. The frozen report includes per-class results, language slices, and a 600-resample family bootstrap. With small and sometimes absent bootstrap class slices, the interval is descriptive.

A temperature grid minimizes log loss on the separate calibration partition. The threshold is selected there with a confidence floor of 0.85, margin 0.30 and zero accepted errors on that slice. Frozen results report abstention and calibration separately from accuracy.

The existing router has fewer output categories. The strict comparison maps production clarification to clarification, and production denial or unsupported to unsupported. An operational comparison additionally combines out-of-scope and clarification. Qwen uses all nine label definitions and exactly the same frozen text. The initial incomplete-prompt comparison is retained as a discarded pilot. The embedding experiment fits on 108 existing-provider vectors and evaluates 54 held-out examples in bounded eight-item batches.

The activation gate requires at least 0.85 macro F1 and 0.70 accuracy per measured language group, zero operational accuracy loss or newly admitted unsupported requests, an approval ledger, and a measured reduction in model calls. The shadow test is independent of execution and cannot grant authority. The current study provides no demonstrated production savings against the hybrid route, which already used zero model calls on this synthetic test.
