---
name: forge-animal
description: Model and animate animals and biological or stylized nonhuman creatures with species-specific body structure, joints, gait, wings, fins or tail. Not for rigid robot animals or generic humanoid motion.
---

# Animal specialist

Read the [common Forge workflow](../../SKILL.md) if not already loaded. For reference-led animals use [reference-led modeling](../../references/reference-led-modeling.md), and for stylized creatures [mascot/creature guidance](../../references/vrm-stylized-subjects.md#mascot-or-creature). Existing Forge organic tests verify blockout, not turnkey animal generation.

1. Determine species or approved creature design, characteristic silhouette, mass distribution, head/neck/spine/limb or wing/fin layout. Mark hidden anatomy as inferred. In a stylized animal, preserve its signature features rather than forcing a human proportion or rig. Use lawful reference material and an accepted base if appropriate; compare it before committing.
2. Establish the inner joint chain then surface masses and joints. Construct and validate the base before fur/feathers/scales, ears, tail or accessories. Keep these distinct when motion requires it; use curves for tapered appendages and separate fur/feather groups if needed. Check face, jaw and eyes as required by species, not a universal human expression set. For symmetry use a center plane only where the design is actually symmetric.
3. Choose locomotion by morphology. Quadruped: walk/trot/run only when requested, foot plants and sequencing, shoulder/hip/spine and paw contact. Bird: wing folding/flap and takeoff/landing if needed; inspect wing/feather layering and limb contacts. Aquatic: body/fin/tail phase and turns, inspect fin deformation and avoid human leg motion. Crawling/other creatures: derive support and timing from the brief. Idle breathing, ear/tail and head orientation are optional secondary motion; no human VRMA gait by default.
4. Inspect body contour, joint deformation, loss of volume, unintended intersections, appendage folding and ground or environment contact in relevant frames. Cross-check views of restored surfaces including back/underside, head detail, feet/wings/tail. Test rig/weights only if animated, actual export reload and target runtime; use editable Blend or GLB for nonhumanoid rigs by default. Do not claim a biomechanical simulation from animation QA.

## 猫型の四足歩行と毛柄の引き継ぎ

- 前脚を胴の一点から振らない。左右別の肩甲骨を胸郭の子に置き、首の下で滑りと回転を作る。肩甲骨の先に上腕を接続し、肘、手根、足先へつなぐ。肩周辺の頂点にも重みを滑らかに配り、総和を1に保つ。肩を先に解き、接地点から肘を逆算する。肩が動いても足は床を滑らないようにする。
- 周期を1として、常歩の接地開始例は左後0、左前0.25、右後0.50、右前0.75。接地率0.65から試す。高速の跳躍走では後脚の蹴りと前脚の受けを分ける。全脚離地は走法に合わせ、常歩には入れない。脚長、体幹、速度に合わせ再調整し、猫の数値を他種に固定しない。
- 1周期の前進量を L、接地率を d とすると、等速時の支持脚は体に対し後方に L×d 移動。支持中の床基準での足先変位、足裏の貫通、関節の到達限界、周期の継ぎ目を別々に検査。接地フラグと実際の接地を混同しない。
- 正面で採用した顔の配色を守り、横へ引き伸ばさない。頬、前脚、背、尾の縞は本数と端点を記録し、静止時のモデル座標で曲面に沿わせる。変形前に頂点色やUVに固定し、肩の動きで模様が泳がないか確認。
- 正面・斜め・横で毛柄を確認。歩きと走りは24fps相当の実フレームで通常速度と骨格付き半速を比較し、肩甲骨を別色で表示。毛柄更新前の動画を最終版として出さない。
