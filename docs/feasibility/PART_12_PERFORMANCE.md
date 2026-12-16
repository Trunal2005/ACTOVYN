# Part 12 performance

The frontend entry was 437.91 kB at Part 11 and 437.99 kB for the Part 12 production build. The VYN renderer stayed at 540.10 kB and keeps the Vite size warning. Workspace features remain lazy-loaded with no added dependencies. Runtime polling stops when the research or model laboratory view is selected.

The current viewport sweep recorded one Chromium DOM-loaded navigation through its first visible heading per route. These are local smoke timings under the current machine and are not comparable against an otherwise equivalent Part 11 navigation run. The historical build output is the direct size comparison. The paired read study reports observed local execution overhead separately from browser timings.

Historical build (local run evidence) · Current build (local run evidence) · Local navigation samples (local run evidence)
