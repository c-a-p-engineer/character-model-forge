# Experimental Forma geometry backend

This is an **opt-in probe** for rigid shapes, not the default Forge workflow. The probe now defaults to [Forma v0.4.5 at its reviewed commit](https://github.com/wrong-nebula/forma/tree/afa9ca56b33616542f741b6ebda256ad27cc92d1), with v0.4.0 retained for matched comparison. It neither installs Forma nor uses it on user assets.

## Provenance and prerequisites

- Node.js 24 or newer, the Forge Python/Pillow environment, and an explicitly acquired checkout at the exact pinned commit. Use its `bin/forma.mjs` directly, not a global npx install or a native executable with the same version string.
- The adapter hashes all selected execution artifacts (entry point, imported loaders/bridge, package metadata used by the entry point, and WASM) before execution. Both audited WASM modules have no imports. The fixed commands use the Node permission model, grant read access to the checkout and bounded read/write to the new output directory only, do not permit child processes, and pass a minimal environment. This is a bounded local smoke runner, not a security audit of all upstream functionality.
- v0.4.5 is **GPL-3.0-or-later** upstream. Forge ships no upstream source, binary or WASM; the external tool is acquired separately. The older pinned v0.4.0 had an MIT license. No new required Forge dependency.

## Reproduce

```sh
git clone --depth 1 --branch v0.4.5 https://github.com/wrong-nebula/forma.git /path/to/forma-v045
git -C /path/to/forma-v045 rev-parse HEAD  # afa9ca56b33616542f741b6ebda256ad27cc92d1
python scripts/forma_probe.py --forma /path/to/forma-v045/bin/forma.mjs --case prop output/forma-prop
python scripts/forma_probe.py --forma /path/to/forma-v045/bin/forma.mjs --case pixel-pin output/forma-pin
python scripts/forma_probe.py --forma /path/to/forma-v040/bin/forma.mjs --revision 0.4.0 --case prop output/forma-old-prop
```

The fixed cases are a head blockout, a through-hole block, an annulus and a simple two-hole pixel accessory. Use a fresh output directory. Each verified run writes the source, GLB, four-view PNG, observed output and provenance.

## Matched comparison (Linux CPU, Node 24.22.3)

Nine separately launched runs per case and version, interleaved in fixed randomized order, identical Forma source, strict evaluate + GLB + PNG. Wall-clock medians include process startup, WASM and render. Separate Blender 4.3.2 import and positional-weld audit found no non-manifold edges in any of the six outputs. Each matched pair preserved bounding dimensions and genus. The pin had 84 triangles on each release.

|Case|Old wall ms|New wall ms|Old GLB bytes|New GLB bytes|
|---|---:|---:|---:|---:|
|Through-hole block|183.8|147.4|16,704|5,304|
|Ring|129.5|154.2|28,588|8,476|
|Pixel accessory|116.9|137.1|10,020|4,188|

The new release shrank GLBs in this suite; the end-to-end speedup was **not uniform**. The upstream kernel timing measures a different workload. Keep Forma as an optional tool for rigid accessories and use Blender/VRM workflows for articulated geometry, UVs, expressions and skinning. A positional-weld audit is not proof of deformation suitability, and an accessory GLB is not a rigged VRM attachment.

## Historical v0.4.0 WASM and Blender comparison

The upstream checkout at revision `4bbf2e2c2a538f0525b4f04617d4bcae69854d07` includes an offline Node CLI and a checked-in WASM engine. The two synthetic adapter cases ran with that CLI on Linux x86-64. Read bin/forma.mjs and lib/index.mjs, verify the commit, inspect the WASM imports and hash all three files. The probe's binary_sha256 identifies the JS entry point in this configuration. The observed WASM SHA-256 was 2040379bd0758a91a57480d25c928bf42f6717cc440bd443aefc9461aed2781f with an empty module import list. Node used no additional npm packages. The native Cargo build and its transitive dependencies were not exercised. The library and its bundled CLI carry the pinned repository's MIT license.

Use a new output directory. The following Blender audit also expects a third synthetic ring for the rigid accessory example.

```sh
cli=/path/to/pinned/forma/bin/forma.mjs
python scripts/forma_probe.py --forma "$cli" --revision 0.4.0 --case head study/head
python scripts/forma_probe.py --forma "$cli" --revision 0.4.0 --case prop study/prop
mkdir -p study/hinge
printf '%s\n' 'hinge = cyl(0.12, 0.05) | cut(cyl(0.04, 0.10))' > study/hinge/model.forma
node "$cli" eval --strict --json --out study/hinge/model.glb --render study/hinge/preview.png study/hinge/model.forma
blender -b -t 2 --python-exit-code 1 -P scripts/forma_blender_compare.py -- study
```

|Fixture|Imported Forma vertices / triangles|Blender vertices / triangles|Non-manifold edges after positional weld, both|
|---|---:|---:|---:|
|Ellipsoid|2,880 / 960|482 / 960|0|
|Block with a bore|438 / 146|72 / 144|0|
|Annular hinge|768 / 256|128 / 256|0|

Forge's strict CLI runs took 0.189 s and 0.212 s for head and prop, including the upstream PNG render. Python plus CLI peaked near 43 MiB. Blender 4.3.2 imported both and produced the expected dimensions. Its native UV sphere had 448 quads. The exported Forma head was triangulated, with positions duplicated across corners and 277 distinct UV pairs. Welding positions for topology inspection says nothing about whether the original UVs, normal seams or deformation loops are suitable for editing. Keep that weld on an audit copy. Compare Blender's mesh construction time separately from CLI time, which includes process launch, export and preview.

The annulus worked as rigid geometry. Compare the part in context at actual presentation size before adding draw or editing cost. These fixtures do not establish an illustrated head, hair UV flow, garment weights, or expression topology. The existing VRM stage still owns rigging, spring dynamics, morphs and MToon.
