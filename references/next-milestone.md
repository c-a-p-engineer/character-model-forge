# Next milestone — Paper VRM

Paper VRM is the next production milestone under [v0.4](../ROADMAP.md#v04--paper-vrm). Start with the four-head fixture. Its editable PNG layers, pivots and validated motions already provide a reference for judging whether the artwork survives the move to a 3D scene. Exporting the textured layers with a VRM 1.0 humanoid rig lets us test external playback and bone control while keeping the input art and the existing 2D work usable.

The four-head prototype has now passed the initial viewer and motion checks. See the [verification results](paper-vrm.md).

## First deliverable and acceptance

1. Build a separate headless export path. Read the saved part textures, origins and pivots. Convert them to textured planar meshes and define the 3D coordinate system, layer offsets, VRM humanoid bone mapping and skin weights. Keep generated files outside Git and preserve the saved PNG rig.
2. Export one four-head `.vrm` and record the Blender and exporter versions, source hash and output path. Verify VRM 1.0, required humanoid assignments and skinned meshes. Load the result in an independent VRM viewer. A Blender round trip can help diagnose export problems. Viewer acceptance stays open until demonstrated.
3. Render the front-facing reference pose plus views about 15° to either side. Compare the front view with the 2D baseline. Review layer order, alpha edges, gaps and exposed planes in the oblique views. Save a comparison sheet.
4. Replay a limited head tilt and hand wave on the exported model. Check that the expected bones move and that the layers follow without major gaps. Save a short verification clip. The follow-up prototype now verifies blink, smile, surprise and five vowel shapes in the same viewer. See the [audio-enabled review](paper-vrm.md#full-body-and-speech-review).

Use CPU/headless tooling for generation and verification where possible. The first gate covers the front and slight oblique views. Profile and rear appearance remain outside the planned supported range. Expand to the other proportions after the first export and viewer gate pass.

## Deferred 2D improvements

The 2-, 4-, and 6-head [narrated baseline](baseline.md) remains the reference for later 2D work. These items are parked while Paper VRM is active.

| Item | What to verify when resumed |
| --- | --- |
| Hand-wave wrist seam | Start on the four-head fixture. Compare local overlap and a small image-space warp at the same peak and in-between frames. Require a smoother contour in close-up, identical neutral pixels, and passing motion checks for all three proportions before replacing the baseline. |
| Elbow and ankle transitions | Review local contour notches in the existing gesture and leg clips. Apply the wrist findings if the same cause is present. |
| Independent front and side hair | The current dedicated control affects the top tuft. Preserve the frontal reference appearance and check the edges while other locks move. |
| More mouth shapes and gaze range | The current rig uses two mouth states and horizontal gaze. Add separate cases for new controls and replay the same saved speech. |
