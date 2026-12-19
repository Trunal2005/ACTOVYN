# Part 23 research

- Three.js [rendering on demand](https://threejs.org/manual/pages/rendering-on-demand.html) and [cleanup](https://threejs.org/manual/pages/cleanup.html) support pausing offscreen rendering, disposing allocated resources and reducing the animation rate when little changes. The existing renderer already pauses and disposes on its lifecycle. Sleeping frames are now capped at 8 FPS.
- [Motion accessibility](https://motion.dev/docs/react-accessibility) and [WCAG 2.2](https://www.w3.org/TR/WCAG22/) inform reduced motion, keyboard focus, reachable approvals and reflow testing.
- [Web animation performance](https://web.dev/articles/animations-guide) and [Web Vitals](https://web.dev/articles/vitals) distinguish rendering overhead from actual user experience. Heading/font readiness is an indicative local measurement, not a Core Web Vitals certification.
- [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) informs preserving negative evidence, human review and verified authorization boundaries.
- [Playwright](https://playwright.dev/python/docs/intro) supports isolated browser checks against the real loopback application.

Existing model evidence and licenses are retained in [model inventory](../final/MODEL_INVENTORY.md). No training or model activation is authorized by this part.
