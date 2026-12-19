# Part 22 performance

Baseline capture used the existing isolated synthetic demo, headless Chrome with software WebGL, and reduced motion. Each of 15 routes was visited at 1440×900, 1920×1080, 1280×800, 768×1024, 390×844 and 320×720. Navigation timing measures DOM content, first heading and local font readiness. These single-run samples are indicative and include machine contention during development. They are neither inference benchmarks nor hardware-GPU FPS guarantees.

Baseline bundle aggregate: 1,156,915 JS bytes (336,446 gzip) and 59,846 CSS bytes (16,105 gzip). Existing renderer remains lazy-loaded with one active canvas. No dependency was added.

| Phase | Routes | Median heading/font readiness (ms) | Landing (ms) | JS bytes | JS gzip | CSS bytes | CSS gzip | Overflow | Max canvas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Before | 15 | 1161 | 6771 | 1,156,915 | 336,446 | 59,846 | 16,105 | 0 | 1 |
| After | 15 | 7189 | 12031 | 1,161,638 | 337,695 | 63,625 | 16,900 | 0 | 1 |

After: 0 page errors and 0 non-loopback requests recorded by the blocking interceptor. The baseline did not install that interceptor. The before and after captures use software rendering and concurrent workstation activity, so timing variation cannot be attributed to the UI alone.

## Uncontended follow-up

After backend tests and publication scans completed, a second reduced-motion run without screenshot generation measured all 15 routes. Median heading/font readiness was 554 ms and landing readiness was 2,001 ms. The earlier after-capture timings were substantially slower under simultaneous browser and backend workload. The follow-up measures navigation only and provides an indicative workload comparison, not a controlled before/after benchmark.

With motion enabled, the actual balanced-quality landing renderer reported 13,996 triangles, 90 draw calls, 25 and 30 FPS, and 1.86 ms and 1.20 ms CPU render-call averages across two sampling windows. Joint values changed during idle. Browser reported FPS includes software-rendering constraints, while render-call duration is not a GPU timer. Historical baseline FPS, GPU memory and idle CPU/RAM were not collected and cannot be compared.
