# Dataset card · ACTOVYN intent v1

207 original synthetic instructions were written for Part 10, with 101 English, 62 Hinglish and 44 Hindi examples. Nine labels cover six executable workflows and three non-executable outcomes. Labels are provisional author annotations. No private workspace text, feedback, historical evaluation prompts, or external dataset was used in fitting.

| Partition | Rows | Paraphrase families | Use |
| --- | ---: | ---: | --- |
| Train | 108 | 27 | Fit vectorizers and classifiers |
| Development | 27 | 18 | Choose the candidate |
| Calibration | 18 | 18 | Fit temperature and choose threshold |
| Frozen test | 54 | 27 | Measure outcomes after candidate selection |

The corpus has 90 named families. The validator found zero across-split family collisions and zero normalized duplicates. Pairwise cross-split token-set Jaccard review flagged zero pairs at 0.80 or above. Shared workflow vocabulary remains expected. Encounter domains and styles are synthetic, with limited variation in code switching and writing conventions. Independent human review is pending. The class balance and measured rates do not estimate the natural user distribution.

[Original prompts](intent-v1.txt) · Validation output (local run evidence) · Frozen test records (local run evidence)
