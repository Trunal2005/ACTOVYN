# Synthetic demonstration

Run the demo in a dedicated store on port 8013. Use a new directory for every new seed. The production workspace on port 8000 and its data are independent.

```powershell
$env:ACTOVYN_KNOWLEDGE_DIR = Join-Path (Get-Location) 'test-output/actovyn-demo-local'
backend/.venv/Scripts/python.exe scripts/serve_actovyn.py --port 8013
```

In a second PowerShell terminal at the project root, run:

```powershell
backend/.venv/Scripts/python.exe scripts/initialize_demo.py
```

1. Open [Document Intelligence](http://127.0.0.1:8013/workspace/documents) and choose **Synthetic demonstration - dispatch desk**. Search for the dispatch cutoff with both documents selected. Compare the two cited values. Ask for the vehicle registration number to demonstrate a question for which these sources contain no evidence.
2. Open [MeetingFlow](http://127.0.0.1:8013/workspace/meeting-flow), choose the same collection, then analyze the transcript. Check its evidence and approve the supported local action if it matches the transcript.
3. Open [Architecture Analyzer](http://127.0.0.1:8013/workspace/architecture) and select the synthetic repository and snapshot. Inspect the import of `close_time` from `clock.py` in `dispatch.py`.
4. In [Action Agent](http://127.0.0.1:8013/workspace/action-agent), try “Summarize the selected documents with citations.” Bind the synthetic collection and documents. Compare with “Push the changes to GitHub,” which is outside the executable workflow registry. To demonstrate a write, bind the reviewed meeting action and code, inspect the preview and approve a local draft.
5. Open the completed read in Artifact Studio, save a revision and download a PDF. Save the run as a Teach Once template, then bind the collection and sources again before replaying it.
6. For local OCR use the [synthetic screenshot](../../demo/fixtures/synthetic-screen.png). For speech import your own short synthetic or expressly authorized WAV, and check the transcript and timestamps before use.

Press Ctrl+C in the dedicated port 8013 terminal to stop the demo. The demo records remain inside the directory you chose. To remove them, close the demo and move that directory to the Recycle Bin. Keep the personal knowledge root separate.

## Narrated recordings

The two edited cuts use the same isolated synthetic scenario. [Play, download or reproduce the recordings](VIDEO_DEMONSTRATION.md).
