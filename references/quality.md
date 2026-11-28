# Quality gates and iteration

The CLI verifies basic rig integrity, alpha coverage and image alignment. The neutral gates are silhouette IoU at least 0.995 and RGB mean absolute error at most 0.1 on the documented light background. The full-resolution alpha difference is also recorded. These tests catch registration and compositing errors.

During the poses and every interpolated frame, a disk around each joint checks for opaque neutral pixels missing from the parent's transformed joint neighborhood. Loss above 12% in any individual disk fails the candidate. A quarter-resolution four-connected test measures new foreground outside the main silhouette component. More than 12 extra pixels or foreground touching a canvas boundary fails the candidate. The thresholds apply to this baseline fixture and motion range. Recalibrate them when the silhouette has legitimately detached components or the source crop touches an edge.

The probes cannot distinguish incorrect clothing attached to moving limbs if the artwork remains connected. Review the wave and step at peak motion and between key poses. Inspect the stationary shirt and shorts for movement or tears. Compare the neutral to the original for identity, head and hair, eye color, clothing, proportions and outlines. Check face overlays at a closer crop for exposed original ink or overwrite of neighboring hair.

| Symptom | First check |
| --- | --- |
| Flying fragments of clothing | Draw a diagnostic ownership map and reroute the limb polygon through the transparent gap. |
| Upper shoulder follows the head | Trace the neck/hair boundary along the visible shoulder line so those source pixels remain on the torso. |
| Missing skin through a bent joint | Confirm the pivot is inside both adjacent forms. Add bounded color-sampled underpaint under both pieces. |
| A detached chip at the ankle | Inspect whether the ankle split cuts through a shoe strap. Move the contour above the shoe and retest rotation. |
| Eyelash doubles or fringe gets painted over | Tighten the eye patch, preserve the fringe edge and keep the close frame short. |

Score with the [ROADMAP rubric](../ROADMAP.md). The automated candidate choice is provisional until visual review. Preserve the best valid checkpoint, including its inputs and report. A neutral score alone cannot justify acceptance.
