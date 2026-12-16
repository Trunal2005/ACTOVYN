# Manual acceptance

Record the application URL, browser or application version, result, and a screenshot or short note with synthetic content. Reproduce failures with a clean tab and record the action that failed. Keep recordings and private files out of shared evidence.

| Check | Steps and expected outcome | Recovery and release effect |
| --- | --- | --- |
| Windows picker | In [ScreenCoach](http://127.0.0.1:8000/workspace/screen-coach), use **Share a screen**. Cancel once, then select a test window. Capture a frame, stop sharing and check that the Windows sharing indicator clears. Repeat by changing modules while sharing. | Close the share from the browser if it persists. Blocks full acceptance of native sharing and track cleanup. |
| Physical microphone | In [MeetingFlow](http://127.0.0.1:8000/workspace/meeting-flow), record a short synthetic sentence, stop, save and transcribe. Play a timestamp and check that audio-derived task approval requires transcript review. | Recheck browser microphone permission or use a WAV import. Blocks physical-microphone acceptance. |
| Narrator and native browser zoom | In [Smart AI Engine](http://127.0.0.1:8000/workspace/smart-engine) and [Action Agent](http://127.0.0.1:8000/workspace/action-agent), enable Narrator and native 200% zoom. Tab through headings, view controls and source selectors. Check focus visibility and announcements. | Reset native zoom and capture the affected control or announcement. Blocks full assistive-technology acceptance. |
| Office layouts | In locally installed compatible software, open the exported DOCX, XLSX and PPTX. Check table wrapping, chart legends, text clipping, and editability. | Reproduce the layout issue in the affected app and save a screenshot. Blocks native Office layout acceptance only. |
| Independent labels | Have an independent reviewer annotate the [frozen scenarios](../../benchmarks/part13/assisted-cases.txt) before seeing predictions. Record disagreements and reapply the original activation gate. | Keep assisted reads opt-in until the independent requirement passes. |
