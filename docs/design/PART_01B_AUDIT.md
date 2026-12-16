# Part 01B design audit

The existing landing page, workspace, guided target, and VYN sleep-to-wake sequence were captured in Chromium before implementation. The backend health route responded. The supplied UI archive and three cutouts were reviewed alongside the original character sheet. Git status reported that this workspace has no Git metadata.

| Observed | Change |
| --- | --- |
| The orb occupied most of the right half of the landing page and competed with a tall, left-aligned headline. The shipped canvas used a ResizeObserver and was already static. | Center the editorial heading over a stationary stippled horizon. Remove the orb and canvas entirely. |
| The welcome banner consumed more vertical space than the composer. Disabled text input and a repetitive grid made the workspace feel like a status dashboard. | Make a draft composer the primary interaction, group tools into dense action rows, and move runtime data to a compact inspector. |
| VYN's sleeping pose showed subtle scale changes in Chromium. Direct wake, guide travel and return existed. Idle character movement and self-started exploration were absent. | Separate hover, direction, posture, expression and shadow from viewport travel. Add an interruptible scheduler that checks available space and interaction state. |
| The existing guide floated far from its target and could cover nearby cards. | Place guidance from available viewport space and keep the highlighted control uncovered. |
| The supplied poses share a frontal view and have no clean joint or head seams. | Keep the three transparent crops and align their facing anchor. Use 2.5D motion and real supplied expressions. |

The design considered [Linear](https://linear.app/) and [Raycast](https://raycast.com/) for compact hierarchy and [Mo](https://www.ms-solutions.in/) for companion interaction. Motion references included the [Web Animations API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Animations_API), [animation performance](https://developer.mozilla.org/en-US/docs/Web/Performance/Guides/CSS_JavaScript_animation_performance), [Pointer Events](https://developer.mozilla.org/en-US/docs/Web/API/Pointer_events), and [reduced motion](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/prefers-reduced-motion).
