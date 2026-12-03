# Experimental Forma geometry backend

Status: adapter implemented and exercised on synthetic geometry using the pinned WASM CLI. See the Blender comparison below. Native CLI execution and deformable character fidelity remain untested. This is an opt-in probe for v0.7, not a replacement for the existing Paper VRM or Blender workflow.

## Upstream and prerequisites

- [Forma source, pinned revision](https://github.com/wrong-nebula/forma/tree/4bbf2e2c2a538f0525b4f04617d4bcae69854d07), CLI version 0.4.0.
- [MIT license](https://github.com/wrong-nebula/forma/blob/4bbf2e2c2a538f0525b4f04617d4bcae69854d07/LICENSE). No upstream code or binary is vendored here.
- The CLI flags and Cargo.lock were inspected. The native CLI depends on the local core and language crates and serde_json. Maintenance, transitive licenses, advisories, executable behavior and Codex Cloud compatibility still require review before adoption.
- Use a reviewed local binary built from the pinned revision in an isolated CPU environment, with the existing Forge Python/Pillow environment. Do not install automatically, use unpinned npx, or process private/untrusted source files with this experiment. The adapter records the executable hash and expected source; a version string alone does not prove binary provenance.

After reviewing the upstream source and dependencies, a prospective build command in its checkout is:

```sh
git checkout --detach 4bbf2e2c2a538f0525b4f04617d4bcae69854d07
cargo build --locked --release -p forma-cli
```

## Reproduce the probe

```sh
python scripts/forma_probe.py --forma /path/to/forma --case head output/forma-head
python scripts/forma_probe.py --forma /path/to/forma --case prop output/forma-prop
```

The synthetic head is an ellipsoid and the prop is a through-hole block. These are shape probes, not reference-derived characters. Each run uses a fresh directory, fixed DSL input, strict evaluation, a bounded local CLI invocation, GLB header/mesh-declaration checks and PNG decoding. Outputs include model.forma, model.glb, preview.png, stdout.txt, stderr.txt and report.json after smoke checks pass. Review the actual four-view preview and independently validate GLB topology before accepting geometry. A smoke pass is not a visual or VRM pass.

## Promotion criteria

Compare Forma and Blender on matched geometry (head, hair blockout, rigid prop, garment shell) with identical dimensions, camera views and CPU resource limits. Record wall time, mesh integrity, triangle count, source fidelity, UV suitability and import behavior. For deforming body parts, require appropriate edge loops and test the existing joint/motion suite after skinning. GLB export is not VRM export; humanoid bones, weights, expressions, toon materials and VRM metadata remain downstream responsibilities. Do not change the existing default backend until positive results demonstrate a meaningful benefit without regression.

No GitHub Actions or external services are required for this probe.

## Pinned WASM CLI and Blender CPU comparison

The upstream checkout at the revision above includes an offline Node CLI and a checked-in WASM engine. The two synthetic adapter cases ran with that CLI on Linux x86-64. Read bin/forma.mjs and lib/index.mjs, verify the commit, inspect the WASM imports and hash all three files. The probe's binary_sha256 identifies the JS entry point in this configuration. The observed WASM SHA-256 was 2040379bd0758a91a57480d25c928bf42f6717cc440bd443aefc9461aed2781f with an empty module import list. Node used no additional npm packages. The native Cargo build and its transitive dependencies were not exercised. The library and its bundled CLI carry the pinned repository's MIT license.

Use a new output directory. The following Blender audit also expects a third synthetic ring for the rigid accessory example.

```sh
cli=/path/to/pinned/forma/bin/forma.mjs
python scripts/forma_probe.py --forma "$cli" --case head study/head
python scripts/forma_probe.py --forma "$cli" --case prop study/prop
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
