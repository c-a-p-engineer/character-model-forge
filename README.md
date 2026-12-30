# Character Model Forge

An AI agent skill and toolkit for turning reference illustrations into rigged 2D, 2.5D, and 3D character models through automated rendering, visual evaluation, and iterative refinement.

参照画像からキャラクターモデルを生成・評価・改善する、AIエージェント向けのオープンソース制作基盤です。

## Status

The first milestone runs in a headless Codex Cloud CPU environment. It builds a transparent billboard and an editable layered PNG rig for the four-head fixture, then renders, evaluates and compares two candidates. The [validation record](references/four-head-qa.md) documents the tested motion range and results.

## 造形ガイド・用語集

- [パラメトリック素体から始める新規3Dキャラ](references/parametric-human-base.md) — 顔の選定、体型の測定、頭部に合わせた髪、配布条件。
- [曲線ベースの造形：ベジェの使いどころ](references/curve-based-modeling.md) — 毛束、マイクアーム、縫い目などの設計と検証。
- [プロシージャル造形・曲線の用語集](references/procedural-modeling-glossary.md) — 日本語を中心に、公式マニュアルや技術資料へリンク。

- [シェーダーと質感の比較ガイド](references/stylized-rendering.md) — 同一モデルでセル塗り・PBRなどを比較し、Face SDFやラインボイルを別工程として検証。

## Goals

- Start from a single reference image and preserve the original character's appearance.
- Support CPU-only, headless execution, especially in Codex Cloud.
- Generate reusable parts, rigs, models, and animation previews.
- Compare renders against the original and iteratively improve the model.
- Keep external dependencies replaceable, pinned, and reproducible.
- Support agents such as Codex, Claude Code, and ChatGPT where their tools permit execution.

## Backends

| Model | Intended use |
| --- | --- |
| Billboard / PNG cutout | Implemented. Static neutral asset tested on the four-head fixture. |
| Layered PNG paper rig | Implemented and tested for guided 2D forward kinematics. SVG export is planned. |
| Mesh rig | Live2D-style facial and body deformation |
| Layered / relief / multi-view sprite | 2.5D depth and limited view changes |
| Paper VRM | Guided continuous meshes for 2-, 4- and 6-head proportions, plus a narrated four-head expression and speech review. [Joint suite and replay](references/paper-joints.md) · [Four-head speech review](references/paper-vrm.md). |
| Stylized / full 3D VRM | Volumetric characters and motion reuse |
| Implicit sculpt (experimental) | [CPU organic blockout probe](references/sculpting.md); hard/smooth field union, coarse/fine sampling and static GLB comparison tested. No rig or VRM export. |
| Forma (experimental) | [Optional rigid geometry probe](references/forma.md); pinned WASM CLI and matched synthetic Blender imports tested. |
| AnyHair (experimental) | [Optional offline hair tool](references/anyhair.md); pinned mesh-to-curves probe. Not a replacement for original hair meshes or rig validation. |

Deformable meshes and broader 2.5D/VRM support are roadmap targets. Paper VRM refers to flat textured meshes with a VRM-compatible rig.

For original art → real 3D, start with [reference-led 3D modeling](references/reference-led-modeling.md). This lane covers static models, game assets, and rigged avatars, with separate acceptance checks for each use. It is a production and verification workflow, not a turnkey image-to-3D generator.

For new rigid robots, mecha, or mechanical shape revisions, start with [procedural mechanical modeling](references/robot-procedural-modeling.md). It covers construction from purpose, parametric shells, joint and attachment checks, and verified exports. It is not a hardware design guide.

For Paper VRM, VRM adaptation, and avatar-specific checks, use the [shared workflow and subject routes](references/vrm-workflow.md): choose the backend and then the human, rigid robot, or mascot guidance. Existing portrait, seam and motion tools are linked only where relevant.

## 分野別の制作スキル

人物用のリグと物・ロボット・動物のリグは別です。ルーターは対象と用途から必要なスキルだけ選びます。

| 対象 | 専門スキル | 主な検品 |
|---|---|---|
| 人間・アニメ人物 | [forge-human](skills/forge-human/SKILL.md) | 素体、顔・髪、衣服、歩行、表情 |
| 物・小物・家具 | [forge-object](skills/forge-object/SKILL.md) | 寸法、面、接続、開閉・回転 |
| ロボット | [forge-robot](skills/forge-robot/SKILL.md) | 外殻、剛体関節、干渉、構造別の動作 |
| 動物・生物 | [forge-animal](skills/forge-animal/SKILL.md) | 種別骨格、支持、歩容、羽・尾 |

[量産ジョブの仕様](references/batch-production.md)と[入力例](templates/batch-v1.json)を使って、モデルごとの作業計画を一括生成できます。

```bash
python scripts/plan_batch.py templates/batch-v1.json --output /tmp/forge-plan.json
PYTHONPATH=scripts python -m unittest discover -s tests -p test_plan_batch.py -v
```

この CLI は **計画・振り分けのみ実装済み** です。自動造形、全種のモーション生成、実モデルの量産検証は未実証です。既存のPNG/Paper VRM等の検証済み機能は下記を参照してください。

## Workflow

1. Analyze the reference image and define character features.
2. Segment or reconstruct parts, recording inferred and occluded regions.
3. Generate geometry, textures, rig, and expressions using the selected backend.
4. Render the reference pose and motion test cases.
5. Evaluate visual fidelity and technical validity; revise only the affected parts.
6. Export the best validated result with its reproducible build inputs and QA report.

## Development

See [ROADMAP.md](ROADMAP.md) for milestones and acceptance criteria, and [AGENTS.md](AGENTS.md) for agent development guidelines.

### Reproduce the initial mission

The tested Cloud image already provides Python 3.13.5 with Pillow 11.1.0 at `/usr/bin/python3`, and FFmpeg/ffprobe 7.1.5 with libx264. On a separate Linux setup, prepare a Python environment using `python -m pip install -r requirements.txt` and install the matching OS tools. Use a new output directory for each build.

```bash
/usr/bin/python3 scripts/forge.py mission \
  examples/fixtures/blonde-red-eyes/rig-4heads.json output/four-heads
PYTHONPATH=scripts /usr/bin/python3 -m unittest discover -s tests -v
```

The mission emits `billboard.png`, `billboard.json`, `comparison.png`, and `report.json`. The selected candidate directory contains `rig.json`, independent `parts/*.png`, transparent poses and the verified `motion.mp4`. The rejected or lower-ranked candidate stays alongside it with its own pose sheet and report. To render a pose from the portable rig directory without the source PNG, run:

```bash
/usr/bin/python3 scripts/forge.py render output/four-heads/bridged output/review-wave.png --pose wave
```

The [guide template](templates/guide-v1.json), [rigging notes](references/rigging.md), [quality gates](references/quality.md), and [dependency audit](references/dependencies.md) describe reuse and operating limits.

### Full-body regression with speech

Use the [motion suite](references/motion-suite.md) to render idle, blinking, horizontal gaze, tuft sway, left and right hand waves, knee and ankle motion, then timed speech. The runner checks each frame and produces one audio-enabled MP4 with numbered scene headers and optional VOICEVOX announcements.

The [saved baseline](references/baseline.md) provides one CPU replay command for all three proportions, a pinned audio dependency list, and the saved verification criteria. The [next model](ROADMAP.md#next-model--four-head-stylized-3d-vrm) is a four-head stylized 3D VRM. See the [Paper VRM backlog](ROADMAP.md#paper-vrm-backlog--shoulder-and-sleeve-deformation) and [2D improvement backlog](references/next-milestone.md#deferred-2d-improvements) for follow-up work.

### Use the agent skill

Place or link this checkout as `~/.agents/skills/character-model-forge` for Codex, or open [SKILL.md](SKILL.md) from the checkout. Keep the supporting directories beside it. For a new illustration, record its source and annotate ownership, pivots, joint reconstruction and expression masks as a separate JSON guide.

## Reference fixtures

The [blonde/red-eyes reference set](examples/fixtures/blonde-red-eyes/README.md) contains three original PNGs with intended 2-, 4-, and 6-head proportions. The two-, four-, and six-head fixtures each have an image-specific rig guide. All three are exercised with the same narrated full-body motion suite. See its [manifest](examples/fixtures/blonde-red-eyes/manifest.json) for provenance.

## License

Project code and documentation are licensed under the [MIT License](LICENSE). Third-party assets, model weights, dependencies, and user-supplied reference images remain subject to their own terms. Generated assets are not automatically relicensed under MIT.
