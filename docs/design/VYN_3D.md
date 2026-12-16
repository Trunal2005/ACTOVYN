# VYN 3D character

VYN is an original, procedural interpretation of the supplied frontal artwork. The character uses a ring-sampled hood shell, beveled visor, curved trims, plated armor, cloak, and separate emissive eye meshes. The non-frontal surfaces are original geometry, including a tapering hood, back armor and cloak. The interpretation is stylized. It does not reproduce fabric folds, detailed hand articulation, or a skinned face from the character sheet.

The root translates in viewport coordinates. The Three.js orientation group turns independently and owns the pelvis. The pelvis parents the spine and two hip chains. The spine parents the head and two shoulder chains. Elbows, hands, knees, feet and eyes have separate pivots. The renderer interpolates every joint toward a time-based pose. Sleeping closes the eyes and lowers the head. Walking alternates hip and shoulder motion with separate knees. Wake, wave, look, stretch, hop, hover, point, drag, tumble and landing use the same pose system. The lab exposes each state and five angles at `/dev/vyn-lab` in Vite development.

There is one active renderer per route. The landing page uses the character and four capability panels. The workspace uses the compact character. The scheduler samples travel curves against reserved control bounds before it starts. Clicking or dragging interrupts travel at the rendered position. Tosses estimate recent pointer speed, cap initial velocity and bounce count, then settle and return home. Dropping on a registered guide target takes priority over throwing. Guide explanations are predefined.

| Mode | Pixel ratio cap | Target update rate |
| --- | --- | --- |
| High | 1.65 | up to 48 Hz |
| Balanced | 1.25 | up to 30 Hz |
| Low | 0.85 | up to 15 Hz |
| Static | Supplied character illustration | No WebGL context |

Reduced motion retains the articulated model in a fixed pose, with direct repositioning. Hidden or offscreen canvases stop drawing. Losing WebGL shows a labeled raster fallback. The renderer disposes of scene objects and releases its context on route change. Local inference lowers render quality and pauses autonomy through completion; the user can also enable Low Resource mode.
