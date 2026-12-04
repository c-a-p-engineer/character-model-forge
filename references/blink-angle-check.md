# Check blink from more than one angle

A frontal blink can hide the iris while the profile still shows a colored sliver. Capture baseline open, candidate open and candidate fully closed from each matching fixed camera, with the same expression setup and viewport. Capture half closure and both independent winks for manual review. Don't move the camera or auto-frame separately per version.

Run `python scripts/blink_angle_check.py manifest.json`. Supply a `pigment` object as in `portrait_review.py` and an `angles` mapping. Each angle points to `baseline_open`, `candidate_open`, and `candidate_closed` PNG paths relative to the manifest, and `eye_boxes` as a list of `[left, top, right, bottom]` arrays, one per visible eye. A profile often has just one such box. Include small disconnected fragments in closed counts. Count only the visible iris color; inspect crops and prefer tight eye boxes to avoid similarly colored hair. A null fraction means the open denominator was zero, not that closure was verified.

Keep open renders byte-identical in decoded RGBA where the patch should affect only blinking. This check is scoped to the supplied angles, expression weights and renderer; it does not establish live tracking or every possible pose.
