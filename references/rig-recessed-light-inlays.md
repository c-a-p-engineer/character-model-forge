# Recessed inlays on rigid avatar shells

If an emissive indicator reads like a sticker, make the dark rim and socket actual geometry rather than adding a raised emissive cube. This works best on a closed, rigid, single-bone shell. Use a separate seat or a material region on thin, deforming surfaces instead of applying this Boolean method to them.

1. After proportions and rest coordinates are final, ray-cast from the viewing side to obtain a surface point and normal. Construct orthogonal tangents on the surface and orient the slot in that frame. Check all prospective rim corners by ray-cast against the original shell. Reject a position that exits the shell, crosses a strong chamfer or has no stable tangent. Do not force a cut when the surface is too thin.
2. Cut an actual shallow pocket with a closed solid cutter. Place a smaller lens parallel to the pocket opening. Keep its front behind the original surface, and leave a gap from the outer rim. Assign any new geometry and the insert to the same rigid bone as the host; rerun rig checks after changing mesh topology.
3. Measure the cavity depth along its local normal with a center ray after the cut. For production, also verify the rim, remaining shell thickness and final manifoldness at multiple stations. Render the front and a grazing angle to check that the shadow reads as a recess rather than an unwanted gap. Inspect the exported file, not just the pre-export stage.

A Blender 4.3.2 trial on 12 slots used center-ray-confirmed recesses with the lens's front behind the original surface. Numerical checks were sampled, not a proof of minimum wall thickness. No private model assets are included.
