# Part 18 local model research

## 18A · Source and existing-model audit

AIR v1 is the existing character TF-IDF logistic regression classifier. AIR v2 is the existing word TF-IDF multinomial naive Bayes classifier. Registry verification checks the released artifacts against their manifest digests and runs both predictors. The existing Qwen, Gemma, embedding and Whisper providers use externally pretrained weights. The production route remains hybrid. The new policy has no execution or approval entry point, and independent activation review is open.

## 18C–18D · Dataset and neural experiment

The authored fixtures create 216 trajectories, 243 states, and 324 structured planning examples. The 27 named scenario families are grouped into training, development, calibration and held-out splits. Each trajectory varies actual observations and permitted recovery actions. Candidate order is seeded, and identifiers, profile names, expected answers, and future effects are excluded from the numerical features. Training-scoped scaling applies to every learned baseline. Development chooses the hidden layer shape before evaluation. No separate human labeled the new cohort. The held-out cases use new names and resource identities with shared synthetic scenario structures. The model is trained for English evidence next steps. The planning set includes limited Hindi and Hinglish examples. Multilingual policy quality has no separate evaluation.

The diagnostics model uses 28 features, 16 tanh hidden units and six action scores. Adam updates the 566 parameters from random initialization. The model tied the linear comparison at 54/54 raw next actions. The deterministic lexical heuristic matched 23/54 and the masked random baseline 14/54. The held-out result exposes how separable this synthetic feature set is, which is why the MLP stays in Model Lab.

A separately authored free-form stress set exposed regressions: 6/8 raw next actions and 5/8 after the confidence and scope gate. It includes ordinary prose without the training template’s field punctuation, archive and scope ambiguity, and a missing-provider case. It did not influence fitting or the threshold. [Stress outputs](../../ml/part18/policy-prose-stress.json)

The separate execution experiment replays 30 synthetic held-out cases against isolated indexed SQLite records through the actual FastAPI read workflow. The broad selected-source comparison had 6/30 successful outcomes, BM25 top-one had 12/30, and the diagnostic recommender with a server-owned scope check had 30/30 under the preset evidence-or-abstention objective. The experiment ran no generative calls or domain writes, and consumed no approvals. Both experimental comparators are fixed to this cohort and task. Broad reads still fulfill different user requests in production. The neural model has no observed advantage over the linear comparator on the state classification test.

[Neural training manifest](../../ml/part18/policy-manifest.json) · [Numerical weights](../../ml/part18/policy-weights.json) · [Live scoped benchmark](../../ml/part18/paired-reads.json)

## 18B · Planning adapter feasibility

The laptop exposed 16 logical CPU threads, 15.68 GiB total memory with 5.18 GiB available at initial measurement, and 3,557 MiB free on an RTX 3050 Laptop GPU. Storage had about 276 GiB free. The selected candidate is Apache-2.0 SmolLM2-135M-Instruct at revision 12fd25f77366fa6b3b4b768ec3050bf629380bac. Provisioning verified the six pinned files including 269,060,552 bytes of base weights. CPU float32 and four threads avoid a CUDA or driver change. The optimizer sees only rank-4 LoRA tensors on the last four attention layers. The preflight requires a finite loss, nonzero finite gradients, changed tensor hashes, and successful reload and disable checks before a longer pilot. The pilot masks the prompt and checks the entire assistant target fits.

[Checkpoint](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/12fd25f77366fa6b3b4b768ec3050bf629380bac) · [PyTorch Windows provisioning](https://pytorch.org/get-started/locally/) · [LoRA reference](https://huggingface.co/docs/peft/package_reference/lora)

## 18E · Actual language-model parameter updates

- Local preflight passed three optimizer updates with finite gradients. It changed all 30,720 adapter values and used about 1.04 GiB peak process working set.
- The full CPU run took 76.725 seconds for 84 AdamW updates on 84 training examples. All 30,720 adapter values changed around a frozen 134,515,008-parameter base. The largest absolute tensor update was 0.097713. The maximum sampled logit change was 20.689. Reloading the weights exactly reproduced their hash and disabling the adapter restored the base logits.
- Mean assistant-token validation loss moved from 2.2485 to 0.4436 on the fixed ten-row development sample. This loss does not measure raw structured planning accuracy. [Training curves](../screenshots/part18-training.png) · [Preflight evidence](../../ml/part18/adapter-preflight.json)

## 18F · Frozen generation and execution comparison

The evaluation compared greedy raw continuations with no cleanup, schema repair, fallback, or planner execution. The adapter improved JSON validity and field agreement. It had zero exact proposals, including zero correctly handled missing or unsupported cases. Raw local Qwen produced JSON on 12/12 matched cases and zero exact proposals. Several outputs confused workflow names with resource references. The Qwen probe used the shared prompt and the verified loopback model, separate from the existing server-owned production planner.

| Run | Examples | JSON | Workflow | References | Outcome | Constraints | Complete | Median seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SmolLM2 simple prompt | 36 | 0 | 0 | 0 | 0 | 0 | 0 | 6.301 |
| SmolLM2 structured prompt | 36 | 0 | 0 | 0 | 0 | 0 | 0 | 6.882 |
| SmolLM2 saved LoRA | 36 | 30 | 13 | 4 | 13 | 19 | 0 | 3.242 |
| Qwen shared prompt, matched subset | 12 | 12 | 0 | 0 | 0 | 0 | 0 | 3.006 |

On the identical twelve-row Qwen subset, the adapter produced 10 JSON objects and zero complete proposals, and both SmolLM2 unadapted conditions produced zero JSON objects. The thirty-case SQLite read experiment evaluated the neural policy only. Planning adapter proposals were excluded from actual workflow execution on the observed scores. [Raw held-out outputs](../../ml/part18/adapter-evaluation.json) · [Matched Qwen output](../../ml/part18/qwen-comparison.json)

## 18G · Registry and Model Lab

The pilot artifact contains 124,096 bytes in local SafeTensors form. The public numerical representation contains 643,020 bytes and round-trips every float32 tensor exactly. Model Lab verifies the numerical artifact and displays recorded base and adapter outputs separately from live synthetic neural scores and server validation. [Public adapter tensors](../../ml/part18/smollm2-lora-weights.json) · [Adapter training receipt](../../ml/part18/adapter-training.json) · [Neural Policy Model Lab](../screenshots/part18-model-lab.webp) · [Adapter Model Lab](../screenshots/part18-adapter-lab.webp)

## 18H · Regression and acceptance

| Surface | Result |
| --- | --- |
| AIR v1/v2 artifacts, digests and diagnostic predictions | Passed. [Audit](../../ml/part18/air-audit.json) |
| Authored grouped datasets, randomized neural fit, saved parameters, and NumPy-to-runtime parity | Passed. |
| Neural paired read execution, withheld prose stress and diagnostic isolation | Executed. The prose stress result limits deployment claims. |
| CPU checkpoint, assistant masking, backward passes, optimizer updates and adapter serialization | Passed with measured, changed weights. |
| Raw generative planning | Formatting improved. Exact task proposals failed on the complete held-out sample. |
| Production authorization and routing | Existing hybrid and exact approval paths govern execution. Research artifacts are diagnostics only. |
| Automated regression | 131 backend tests and 21 frontend tests passed. Strict TypeScript and the Vite build passed. |
| Independent annotations and production model promotion | Pending independent evaluation. |

## Zero-Cost Compliance Report

The verified research wheel set has 26 wheels totaling 150,678,489 bytes. The resolver fetched a 619,356,958-byte earlier candidate wheel, and the isolated environment instead uses the smaller 110,859,971-byte CPU PyTorch 2.9.1 wheel. The wheel manifest records exact licenses, byte counts and hashes. Runtime gains no dependencies from this environment. Inference and training ran locally on existing hardware. Cloud training, paid inference, billing activation, payment information and hardware purchases were all absent. Actual additional expenditure, mandatory additional runtime expenditure and the maximum authorized additional expenditure are each ₹0. [Training wheel audit](../../ml/part18/training-dependencies.json) · [Budget policy](../../ZERO_COST_POLICY.md)
