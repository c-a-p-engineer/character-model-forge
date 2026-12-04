# Compare garment-region visibility across animated poses

Render a depth-tested debug pass: make the target material region bright magenta (for example a thin UV band at the hem), all other surfaces black, and the background neutral. Keep camera, framing, animation sample times, rig, UV region, depth writes and occluders identical across the old and new asset. Export lossless PNG, separately from the beauty renders; materials and display colors in the actual VRM are unchanged. If an alpha-cutout surface can occlude the sampled region, preserve its original cutout.

Run `python scripts/region_visibility.py matches.json` with a JSON array of pairs. Each pair has `frame` (a label including camera and phase), two relative PNG paths `baseline` and `candidate`, and optionally `crop` = [left, top, right, bottom]. Report per-frame counts, including worst phases. Open representative corresponding normal-color frames and check a neutral silhouette for unwanted changes.

This is projected visibility, not intersection volume or depth. A shape change can make a region larger in projection as well as unocclude it; do not treat a higher count as collision proof. Look at matching unobstructed frames and the extreme-pose beauty frames before accepting a change. Do not infer behavior for other motions or cameras.
