# Part 22 motion system

VYN uses its existing original articulated Three.js rig. The idle pose adds slower breathing, alternating knee weight, asymmetric shoulder sway and bounded gaze. Blinks vary smoothly with time and working pose applies small opposite forearm movements. The existing sleeping, waking, walking, hover, greeting, guiding, stretch, playful, dragging, tumbling, landing, thinking, working, success and error states continue to use actual application events or explicitly decorative idle gestures.

The renderer retains its one-active-renderer design, visibility observer, hidden-page pause, cleanup and existing quality limits. Reduced motion uses fixed targets, and static quality retains the illustration fallback. Capability card transitions are limited to border/background properties and disabled with reduced motion. A new animation or pose must never imply task completion without a corresponding actual application event.
