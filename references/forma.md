# Experimental Forma geometry backend

Status: adapter implemented; real engine execution, visual fidelity, and VRM interoperability **not yet tested**. This is an opt-in probe for v0.7, not a replacement for the existing Paper VRM or Blender workflow.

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
