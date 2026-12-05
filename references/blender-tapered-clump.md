# Optional Blender tapered clump conversion

Give each strand a small ordered set of 3D Bézier guide points. Vary the radius toward the ends, and set the bevel size in the same units as the points. The output has one positions array and one triangle index array per clump. This script welds duplicate cap vertices and verifies paired, oppositely oriented edges. It creates no rig, weights, surface attachment, UV map or collision; place the guides deliberately and test correspondence against actual rigged geometry. Use this for a small set of stylized solid clumps, not dense particle hair. Does not change the default Forge dependencies.

Blender 4.3.2 CPU fixture smoke test: `blender -b -t 2 --python-exit-code 2 -P scripts/tapered_clump_mesh.py -- tests/fixtures/tapered-clump-guide.json /tmp/new-tapered-output.json` produced a closed component (128 vertices / 252 triangles). The output must not already exist.

Concepts: [Blender curve geometry and taper](https://docs.blender.org/manual/en/dev/modeling/curves/properties/geometry.html), [Clump Hair Curves](https://docs.blender.org/manual/en/4.5/modeling/geometry_nodes/hair/guides/clump_hair_curves.html).
