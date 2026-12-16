# Custom intent-router benchmark

## Frozen comparison

The reported test has 54 authored prompts in 27 families. Nine-class scores use all trained labels. Hybrid maps production denial and unsupported outcomes to the same non-executable class. Hybrid currently groups out-of-scope requests with clarification, giving 51/54 exact for the separate operational comparison.

| Method | Frozen exact | Macro F1 | Fit duration on this CPU |
| --- | ---: | ---: | ---: |
| Majority | 6/54 | 0.022 | — |
| Existing lexical and full hybrid | 45/54 | 0.811 | — |
| Raw Qwen with nine label definitions | 35/54 | 0.614 | — |
| Multinomial NB, word TF-IDF | 44/54 | 0.804 | 20.97 ms |
| Logistic regression, word TF-IDF | 48/54 | 0.874 | 42.08 ms |
| Logistic regression, character TF-IDF, selected | 50/54 | 0.924 | 278.99 ms |
| Logistic regression, word and character TF-IDF | 52/54 | 0.961 | 277.69 ms |
| Linear SVM, word and character TF-IDF | 52/54 | 0.961 | 61.18 ms |
| Existing Qwen3 embeddings plus trained logistic regression | 53/54 | 0.981 | 78.56 ms after embedding |

The selected character logistic regression and combined SVM tied on development accuracy and macro F1. The declared tie rule selected the character model before the frozen comparison. Combined features and embedding results remain informative follow-up candidates. The initial raw prompt omitted six workflow definitions and scored 7/54. It was retained and the replacement prompt supplied all definitions without modifying the corpus or trained candidates. Initial raw prompt results (local run evidence) · Complete raw comparison (local run evidence)

## Failure and selective results

All six true unsupported requests were identified. One legitimate single ticket with negated publication was predicted as unsupported. Another single draft was predicted as a batch. The model correctly classified five of six clarification examples, five of six unrelated questions, and four of six single drafts. Four remaining executable workflow categories and the batch class each achieved six of six recall. The 95% family-bootstrap interval was 0.860–0.982 for accuracy and 0.730–0.969 for macro F1.

Temperature scaling lowered frozen expected calibration error from 0.565 to 0.062. At confidence 0.85 and margin 0.30, 39/54 were accepted for diagnostics, giving 72.2% coverage and zero observed accepted errors. Four incorrect top predictions fell below the threshold. The small calibration and test sets limit assurance for other populations. Calibration and risk-coverage (local run evidence) · Per-class report (local run evidence) · Confusion matrix (local run evidence)

## Latency and activation

Numerical runtime probabilities matched the training implementation to within 1e-8 on all 54 cases. The final warm classification median was 0.178 ms with a p95 of 0.343 ms. The 1,720,205-byte model uses existing CPU and memory. Final cold local load measured 32.10 ms. Local API medians were 4.31 ms for hybrid and 5.56 ms with shadow on that run. Raw Qwen took 1,761 ms median. The embedding experiment took 21 batches and about 1,230 ms median per batch.

The frozen hybrid and shadow selected outcomes matched for 54/54. The learned prediction differed from the hybrid diagnostic outcome on 11 requests. Both production branches used zero Qwen calls, so the activation threshold requiring a demonstrated reduction was unmet. Hybrid stays the default. Explicit direct workflow selection and Teach Once retain their zero-classification execution route. Latency records (local run evidence) · Activation decision (local run evidence)
