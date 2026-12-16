# Model card · ACTOVYN intent router v1.0.0

The selected classifier is multinomial logistic regression over character 3–5-gram TF-IDF with 7,812 fitted features. It was trained on 108 local synthetic prompts using scikit-learn 1.7.2 and one CPU thread. Development macro F1 selected the candidate. Declared ordering broke its tie with the combined-feature SVM. The separate 18-row calibration slice selected temperature 0.2 and a confidence threshold of 0.85 with a top-two margin of 0.30.

The frozen 54 requests yielded 50 exact, 0.924 macro F1 and 39 accepted diagnostics with zero accepted errors observed. English accuracy was 24/27, Hinglish 17/18 and Hindi 9/9. A small sample limits all results, especially Hindi and workflow-level estimates. Single issue draft recall was 4/6. The model can confuse a local draft with a batch operation and an unrelated conversational request with clarification.

Intended use is a local diagnostic and opt-in shadow comparison for ACTOVYN's supported instructions. The model has no workflow or approval authority. The hybrid router keeps its production role. A supported class cannot substitute for scoped records, validated planning, or exact approval. No official Hindi text-shaping claim follows from classification performance.

Runtime artifact is 1,720,205 bytes of numerical JSON. Cold load measured 32.10 ms in the final local parity run. Median warm prediction measured 0.178 ms. The runtime uses bounded standard-library math and never deserializes executable model objects. No new pretrained weights, GPU, or cloud service are required. Verify the controlled registry pair with the runtime command and keep hybrid selected during any rollback.

[Model artifact](registry/intent-v1.json) · [Experiment record](registry/evaluation-v1.json) · [Benchmark](../docs/feasibility/CUSTOM_ML_ROUTER_BENCHMARK.md)
