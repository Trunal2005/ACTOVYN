# Part 23 final acceptance

This is a release-candidate checkpoint. Independent human review count remains zero. The existing 56-case blind package is available in [Independent review](INDEPENDENT_REVIEW.md). Have a consenting reviewer complete the worksheet independently, preserve their original annotation and record disagreements before disclosure of the gold labels.

## Physical acceptance — USER ACTION REQUIRED

Use the isolated synthetic demo, and record only a pass/fail and a short non-sensitive observation.

- Record a brief neutral microphone sample and check the transcript.
- Share a synthetic window using the native Windows picker, capture then stop.
- Use native browser toolbar zoom and verify focus, reflow and approval access.
- Use Windows Narrator to read navigation, dialog and approval labels.
- Ask independent participants to complete a typical evidence-read and approved draft workflow.

The existing [manual acceptance](MANUAL_ACCEPTANCE.md) contains detailed steps. Automated tests cannot establish these physical or independent observations.

Historical deliverables and demonstration footage remain available. See [Part 23 progress](../development/PART_23_PROGRESS.md) for current automated evidence and pending work.

A separate archived source build and backup/restore round trip passed. The restored synthetic database passed SQLite integrity checking and preserved record counts. Every requested route returned HTTP 200 and the test server stopped cleanly. Clean-machine installation and the remaining physical, human and broader concurrent acceptance gates remain open.
