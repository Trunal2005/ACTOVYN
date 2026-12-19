# Part 22 UI research

The design retains ACTOVYN's existing local Inter and Instrument Serif fonts, restrained cyan accent, graphite workspace, and original procedural VYN. The following public documentation informed the implementation.

- [Motion for React](https://motion.dev/docs/react) provides the existing animation primitives. [Accessibility](https://motion.dev/docs/react-accessibility) recommends reduced-motion alternatives.
- [Three.js documentation](https://threejs.org/docs/) supports the existing articulated mesh and renderer lifecycle. The existing one-renderer limit, visibility pause and disposal remain in place.
- [Animations and performance](https://web.dev/articles/animations-guide) explains compositing-friendly transitions. The capability cards avoid expensive animated layout.
- [WCAG 2.2](https://www.w3.org/TR/WCAG22/) informs semantic headings, link controls, visible focus and motion preferences.
- [Playwright screenshots](https://playwright.dev/python/docs/screenshots) informs actual viewport captures. Screenshots are produced using local synthetic workspace data.
- [React Bits](https://www.reactbits.dev/) provides context for the existing BlurText inspiration. No premium component was introduced.

Waveform peaks are computed from the selected stored recording using the browser's native AudioContext, and risk coverage uses already reported evaluation values in native meters. No models, packages, premium components, external assets or online inference are introduced.

## Public product reference review

Public homepage review confirms several relevant patterns. Linear presents workspace context and activity together. Raycast emphasizes keyboard-oriented entry and clear availability. Vercel groups a large capability set by purpose. Claude's public page introduces document and code creation alongside conversation, and ChatGPT places task entry at the top of the experience. ACTOVYN retains its own character, color system and local-workflow structure.

[Linear](https://linear.app/) · [Raycast](https://www.raycast.com/) · [Vercel](https://vercel.com/) · [Claude](https://claude.ai/) · [ChatGPT](https://chatgpt.com/)
