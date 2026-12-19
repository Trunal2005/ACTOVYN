# Screenshot provenance

The landing images show ACTOVYN's built localhost application in clean Chromium contexts. The hero uses the procedural WebGL VYN at 1440 × 900. The full desktop view uses a 1280 × 720 viewport, and the mobile view uses a 390 × 844 touch viewport. The full and mobile captures include the complete page at their native widths.

Feature screenshots use only the isolated synthetic workspace. The selected actions, sourced citations, model predictions and artifact revisions originate in the running ACTOVYN application. The browser screenshot buffers were encoded to WebP without resizing. The gallery can be reproduced with frontend/tests/capture_showcase.py and a synthetic receipt. [Playwright screenshots](https://playwright.dev/python/docs/screenshots)

[Part 15 document citation](demo-citation.webp) is a frame from the narrated showcase.

Part 21 captures `part21-landing.webp` and the workspace, Action Agent, MeetingFlow, ScreenCoach, Artifact Studio and Model Lab screenshots from the actual built application using a disposable local acceptance store. The Model Lab screenshot includes a fresh AVE prediction. The original product gallery remains available in the repository history. The browser capture script is `frontend/tests/part_21_acceptance.py`.

Part 22 screenshots are captured from the built isolated synthetic demo on loopback. Hero and feature images use 1440 × 900; the mobile capture uses 390 × 844. The full landing capture includes the entire desktop page. The Model Lab capture depicts its current workspace rather than the older Part 21 live AVE prediction. The original walkthrough media remains historical footage. Reproduce the current capture with frontend/tests/part_22_visual.py.
Part 23 updated screenshots depict the actual rebuilt synthetic demo at 1440 x 900, with the landing full and mobile variations. The 15-route matrix used seven viewport sizes. Historical captures are retained.
