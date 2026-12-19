# Part 23 performance

Both visual passes use the previous Part 22 production configuration and the Part 23 build, the same Chrome executable, synthetic demo, reduced-motion setting, viewport sizes and local assets. The comparison records first heading and font readiness plus aggregate scripts and CSS. Workstation contention remains a confounding factor if other tasks are active. It is not a matched repeated cold/warm trial and cannot establish causal speedup.

The existing renderer uses WebGL disposal, visibility checks and quality settings. The sleeping character now renders at most 8 FPS, and a completed command no longer holds the resource-saving profile solely because its last phase remains terminal. Dedicated hardware GPU, p95 frame intervals and full concurrent speech/inference performance remain unverified.

| Measurement | Part 22 baseline | Part 23 after |
| --- | ---: | ---: |
| Routes | 15 | 15 |
| Viewport checks | 90 | 105 |
| Median route readiness | 976 ms | 1226 ms |
| Landing readiness | 4241 ms | 4570 ms |
| JS bundle | 1,161,638 B | 1,161,876 B |
| JS gzip | 337,695 B | 337,767 B |
| CSS bundle | 63,625 B | 63,625 B |
| Page errors / outside requests | 0 / 0 | 0 / 0 |

The after matrix adds the requested 1024-pixel viewport and uses the same local data and browser. The observed median is 250 ms slower. Because surrounding workloads and screenshot cadence differ, this result is not a controlled causal regression estimate. Further matched repetitions under fixed cold and warm cache conditions remain pending.

## Matched repeated production benchmark

The previous commit was built from a separate Git archive using its own backend source and the same installed Python and npm dependencies. The Part 23 server used the updated production source. Each ran on loopback with an independent SQLite backup of the same synthetic demo database and copied originals, the same optional provider configuration and no test writes. One Chrome browser used identical 1440 x 900 reduced-motion contexts and alternated phase order over three repetitions of five routes. Cold timings used fresh browser contexts; warm timings immediately revisited the same route within the same context. Each condition has 15 measurements. Heading and local font readiness is the measured endpoint.

| Condition | Part 22 median | Part 23 median | Part 22 p95 | Part 23 p95 |
| --- | ---: | ---: | ---: | ---: |
| Cold | 296.6 ms | 312.0 ms | 632.8 ms | 438.9 ms |
| Warm | 152.3 ms | 163.1 ms | 529.7 ms | 317.4 ms |

Observed medians rose by 5.2% and 7.1%, while the measured tails fell. Individual-sample variance, five-route coverage and the modest sample size limit interpretation. These measurements neither establish universal performance improvement nor actual hardware GPU utilization. Full raw timings remain in the excluded local Part 23 evidence directory.

## Actual renderer check

Fresh software-WebGL browser context at 1440 x 900 measured the workspace sleeping pose at 8 FPS, awake greeting at 30 FPS, and low-quality sleeping at 8 FPS. Sleeping/awake/low CPU render-call averages were 0.93, 0.72 and 0.81 ms, with 12,940 triangles and 55 draw calls in each sample. Static quality removed all canvases and restoring balanced quality restored exactly one. The GPU timings and hardware-renderer comparison remain unmeasured.
