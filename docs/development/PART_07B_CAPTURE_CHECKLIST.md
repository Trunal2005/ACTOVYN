# Manual ScreenCoach capture verification on Windows

All rows below are **NOT RUN** as manual checks. Automated Chromium used an isolated, named synthetic browser tab. The permission-denial UI test injected a rejected browser API call.

Open the running [ScreenCoach](http://localhost:5173/workspace/screen-coach). Put disposable, different marker text in a browser tab and a text-editor window. Use an otherwise empty display for whole-display sharing. Only capture these test surfaces.

| Check | Steps and expected observation |
| --- | --- |
| Native denial | Open Share a screen and dismiss the picker. The decline message appears, there is no live preview, and screenshot upload is available. |
| Native application window | Select the text editor in the Window tab of the browser picker. Confirm the source indicator and capture its marker once. Analyze and select its OCR region. The highlight aligns with the visible marker. |
| Native full display | Select the disposable display in the Screen tab. Confirm the Display indicator. Capture and analyze once. Source text and overlay align. |
| Native revocation | While analysis is active, use the browser's Stop sharing control. The preview turns historical, OCR output clears, and the request stops or the result is discarded. |
| Change or switch surfaces | Modify a large marker, ask about the previous marker, then switch using the native picker. The old evidence clears. Capture the new surface explicitly and verify only the new marker is cited. Repeat while cancelling the picker and verify the original surface remains. |
| Sizing and scaling | Repeat at 80%, 100%, and 125% browser zoom, 100% and 150% Windows scaling, and while resizing the shared window. Check image dimensions and overlay alignment at each setting. |
| Redaction and cleanup | Crop and redact a marker before sending it at two sizes. Check the local request contains only the edited image. Exercise Pause, Resume, Cancel, Stop, Clear, and navigation away with an active track. Verify the previous evidence fails lookup and that each new share opens a picker. |

Record browser and Windows versions, source kind, scale, test time, result, and synthetic screenshots under `test-output/part-07b/`. Capture freshness is based on sampled pixel differences. Include a small or transient change to characterize any missed invalidation.
