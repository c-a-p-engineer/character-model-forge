# Continuous armor shells with openings

If a face plate reads as separate panels stuck to a sphere, set the shell envelope and the aperture before building accessories. Joining objects in the editor does not weld a continuous surface; inspect the actual mesh connectivity.

1. Define matching outer and inner cross-sections with explicit stations at the lower and upper edges of the aperture. Use the same perimeter indexing on the two walls. Make the aperture integral by omitting homologous panels from each wall and bridging the perimeter to build the return walls. Finish the ends and orient the outer and inner normals consistently. The shade break between materials does not have to be an additional panel.
2. Keep the optical insert separate and behind the opening; check that it remains inside the opening in the profile and oblique renders. If the optic uses morphs and the visor has planar breaks, divide the moving geometry at the same breaks and avoid moving it across those breaks. Small fastener or sensor pockets are appropriate for a local Boolean subtract from the closed shell. See [inlay pockets](rig-recessed-light-inlays.md).
3. Test actual exported geometry. Count connected components and boundary/nonmanifold edges; calculate oriented volume and check consistent winding. Render the bare shell without the insert so thickness and opening can be inspected. Neither a valid mesh nor a few good renders establish collision clearance, adequate wall thickness everywhere, or absence of self-intersections. Sample the optic and articulation separately, in both the authoring tool and the exported rig where relevant.

Alternative methods: a solid Boolean workflow is appropriate for a few openings in a block with clean surface boundaries; voxel remesh is useful for joining a rough volume, then rebuild sharp boundaries deliberately; dimensioned CAD becomes valuable when thickness and fit are the primary output. These are selection criteria, not claims that all methods were benchmarked.

A headless Blender 4.3 loft trial checked one connected closed shell after beveling and a small sensor-pocket cut. No production image or geometry is included.

Official references: [Bridge Edge Loops](https://docs.blender.org/manual/en/5.1/modeling/meshes/editing/edge/bridge_edge_loops.html), [Boolean Modifier](https://docs.blender.org/manual/en/4.1/modeling/modifiers/generate/booleans.html), [Remesh Modifier](https://docs.blender.org/manual/en/4.4/modeling/modifiers/generate/remesh.html).
