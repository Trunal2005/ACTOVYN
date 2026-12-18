# Independent evaluation

**USER ACTION REQUIRED. Reviewer count 0.** The owner confirmed reviewers are unavailable for this session. No independent agreement, annotation accuracy or adjudication is asserted.

Share only [the 56-case blind AVE package](../../ml/part20/blind-review.json) with two or three consenting students or faculty members. It contains opaque review IDs, questions, proposed answers and candidate passages. Gold labels, model names, scores and predictions are absent. Keep [the coordinator key](../../ml/part20/review-key.json) out of reviewer material. For each case, request an independent label (supported, contradicted or insufficient), expected answer and evidence, whether clarification or abstention is needed, a short rationale and optional confidence 1–5. Use anonymous reviewer IDs and obtain permission to aggregate responses.

Return JSON arrays with `id`, `label`, `rationale`, and optional `confidence`, `expectedAnswer`, `evidence`, `clarify`, and `abstain`. Preserve the original files. The existing importer validates IDs and allowed labels before measuring agreement.

```powershell
python ml/part20/score_review.py reviewer-a.json reviewer-b.json
```

Use the [independent AIR review workflow](INDEPENDENT_REVIEW.md) for routing labels. Discuss disputed cases after independent submissions and save a separate adjudicated file with rationale. Original responses and the provisional frozen key remain available. No automatic activation follows.

## Five usability tasks

1. Upload a public document and answer a question with a citation.
2. Review a non-sensitive meeting transcript and identify an actionable item.
3. Create a local draft after inspecting the exact approval preview.
4. Export a PDF and open it to verify content.
5. Bind a saved workflow to fresh inputs and replay it.

Record anonymous ID, task success, elapsed seconds, errors, confusing controls, and one improvement suggestion. Ask participants to rate ease from 1 to 5 and identify the most difficult action. No survey responses exist yet.
