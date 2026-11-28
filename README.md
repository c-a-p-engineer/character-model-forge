# Character Model Forge

An AI agent skill and toolkit for turning reference illustrations into rigged 2D, 2.5D, and 3D character models through automated rendering, visual evaluation, and iterative refinement.

参照画像からキャラクターモデルを生成・評価・改善する、AIエージェント向けのオープンソース制作基盤です。

## Status

Early planning / pre-alpha. The roadmap is defined; the generation pipeline and installable skill are not implemented yet.

## Goals

- Start from a single reference image and preserve the original character's appearance.
- Support CPU-only, headless execution, especially in Codex Cloud.
- Generate reusable parts, rigs, models, and animation previews.
- Compare renders against the original and iteratively improve the model.
- Keep external dependencies replaceable, pinned, and reproducible.
- Support agents such as Codex, Claude Code, and ChatGPT where their tools permit execution.

## Planned model types

| Model | Intended use |
| --- | --- |
| Billboard / PNG cutout | Simple motion and faithful appearance |
| Paper rig / SVG rig | Articulated 2D animation |
| Mesh rig | Live2D-style facial and body deformation |
| Layered / relief / multi-view sprite | 2.5D depth and limited view changes |
| Paper VRM | Flat textured geometry with a humanoid rig |
| Stylized / full 3D VRM | Volumetric characters and motion reuse |

These are planned targets, not currently supported features. Paper VRM is a project term, not a separate VRM standard.

## Planned workflow

1. Analyze the reference image and define character features.
2. Segment or reconstruct parts, recording inferred and occluded regions.
3. Generate geometry, textures, rig, and expressions using the selected backend.
4. Render the reference pose and motion test cases.
5. Evaluate visual fidelity and technical validity; revise only the affected parts.
6. Export the best validated result with its reproducible build inputs and QA report.

## Development

See [ROADMAP.md](ROADMAP.md) for milestones and acceptance criteria, and [AGENTS.md](AGENTS.md) for agent development guidelines.

Candidate tools include Python, OpenCV, Pillow, Blender, PixiJS, and VRM tooling. No external GPU service or proprietary editor is required for the initial target.

## Reference fixtures

The [blonde/red-eyes reference set](examples/fixtures/blonde-red-eyes/README.md) contains three original PNGs with intended 2-, 4-, and 6-head proportions. Start with the four-head fixture, then test the other two for generalization. See its [manifest](examples/fixtures/blonde-red-eyes/manifest.json) for provenance.

## License

Project code and documentation are licensed under the [MIT License](LICENSE). Third-party assets, model weights, dependencies, and user-supplied reference images remain subject to their own terms. Generated assets are not automatically relicensed under MIT.
