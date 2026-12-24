# AnyHair: optional local hair-tool probe

[AnyHair v1.3.0](https://github.com/baitouwuya/any-hair/releases/tag/v1.3.0) converts a polygon hair volume to editable groom curves; it is an external Apache-2.0 tool, not a Forge skill or a replacement for mesh modeling. Forge supplies an opt-in adapter and decision checks. No upstream binary, user mesh, or generated output is included.

## When to choose it

- Start with a duplicate of just the hair (not an entire private character). Separate a closed hair volume from open strips. Use the original mesh plus separate color slots for the main anime locks, bangs and inner hair.
- Run the closed volume and an open strip separately under the same settings. Record valid curve counts and root/tip placement; low count or large gaps means **do not use as a full replacement**. A closed rear shell passed this probe, while the open strip on the same rig produced almost no usable strands.
- Prefer a few guide directions for secondary movement or narrow surface accents. Keep opaque silhouette geometry and the original palette. A generated groom is not automatically attached, weighted, collision-checked, or simulated.
- Compare front, both three-quarter views, profiles and rear at the same scale. Animate neck yaw, a nod and a blink; look for scalp sliding, delayed tips returning to rest, eye/eyewear clipping and pink inner-color retention. Inspect the original hair and new approach side by side. Maintain a fallback rather than overwriting originals.
- The probe only tests the offline WASM groom. Blender add-on installation, Hair Cards, native CLI, XPBD, Alembic and VRM exports are separate validation paths, not marked working by this test. Curves may need conversion to mesh-based motion for an avatar export.

## Reproduce in a local Linux CPU environment

Requirements: Node.js 18+, local Playwright and a compatible Chromium (SharedArrayBuffer support), and an explicitly acquired, reviewed checkout. The adapter checks SHA-256 for each selected solver file before execution and serves only five pinned files to a loopback browser. No runtime downloads, account, telemetry requirement or global install. Run it on an isolated renderer for non-public inputs. Give it a triangulated, positive-index OBJ in meters, +Z up, +Y front. The optional `--head` is a separate collision proxy in the same coordinates (UVs are not used by this adapter). The fixed probe uses 4,096 requested hairs and deterministic seed 12.

~~~sh
git clone --depth 1 --branch v1.3.0 https://github.com/baitouwuya/any-hair.git /path/to/any-hair-v1.3.0
git -C /path/to/any-hair-v1.3.0 rev-parse HEAD   # 77e1a58f20c695d42f1124364e97740c1180e09f
node scripts/anyhair_probe.cjs \
  --checkout /path/to/any-hair-v1.3.0 \
  --hair /path/to/hair.obj --head /path/to/proxy.obj \
  --chromium /path/to/chromium --out output/anyhair-probe
~~~

Use `FORGE_PLAYWRIGHT_PATH` when Playwright is already installed outside the checkout. The new output directory contains `curves.json` (guide and render points plus offsets) and `manifest.json` (pinned solver and input hashes, counts, and limits). The offsets delimit successive polylines. Import them as Blender Hair Curves only after comparing to the source. This tool does not upload assets or alter Forge's default workflow.
