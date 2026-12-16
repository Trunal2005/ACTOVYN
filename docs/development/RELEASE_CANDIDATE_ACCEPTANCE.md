# Part 12 release-candidate acceptance

| Area | Observed result |
| --- | --- |
| Backend and frontend | 116 backend tests and 21 frontend tests passed. TypeScript and Vite production build passed. One existing backend deprecation and the existing large renderer chunk warning remain. |
| Responsive UI | Chromium checked 15 routes at four widths including 320 px, with no recorded page errors or external HTTP requests. Edge and Brave each passed five-route layout smoke at 1366 px and 390 px. |
| Accessibility | Keyboard activation, short-viewport navigation, and 200% CSS zoom on the Engine were verified. Screen reader behavior and native browser zoom remain open. |
| VYN | The real browser recording shows autonomous travel, drag and toss, and return to dock. Measured sleep joint positions changed with one canvas. Reduced motion disabled animations. |
| OCR and speech | A synthetic ScreenCoach screenshot produced four OCR regions and cleared from the visible session. A synthetic MeetingFlow WAV produced one timestamped English segment awaiting review. Both used real native providers with no external HTTP requests. |
| Planner and agent | Planner operation label matched 15/16 retained prompts. Six registered workflows covered by ten isolated scenarios. The write ledger shows four authorized approval consumptions, no unauthorized or duplicate consumption, and rejection of a stale confirmation. |
| Experimental reads | Hybrid 17/21 and assisted 19/21. One hybrid success regressed. Hybrid remains the default. |
| Research exports | PDF, DOCX, PPTX, XLSX, Markdown and plain text passed parser and digest checks. The PDF pages were rasterized locally. The presentation contains eight editable slides. The workbook has a chart and zero formula cells. Native Office layout checks remain open. |
| Local startup | 26 loopback links responded with HTTP 200, including app routes and provider readiness endpoints. |
| Full release acceptance | Open. Module-specific redesign, native screen selection, assistive technology, Office rendering and complete functional inventory still require review. |

Verified links (local run evidence) · Browser results (local run evidence) · Compatibility (local run evidence) · Accessibility (local run evidence) · VYN recording (local run evidence) · VYN motion measurements (local run evidence) · Native media regression (local run evidence) · Workflow regression (local run evidence) · Approved-write ledger (local run evidence) · Export validation (local run evidence) · [Part 12 progress and cost report](PART_12_PROGRESS.md)

## Manual acceptance checks

- In ScreenCoach, choose **Share a screen**, select a test window in the Windows picker, capture a frame, then stop and confirm Windows clears its sharing indicator. Repeat with picker cancellation and navigation away while sharing.
- In Smart AI Engine and Model Lab, use the browser's native zoom at 200% and tab through each view. With Windows Narrator, check heading navigation, announced active view, focus order and status updates.
- In locally available Office applications, open the exported DOCX, XLSX and PPTX. Inspect table wrapping, chart legends and slide text, and confirm editable elements remain editable.
- Have a second reviewer independently label the frozen assisted-read cases before reconsidering activation. Record disagreements and rerun the same gate if labels or routing change.
