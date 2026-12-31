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

## 鳥類の写実造形と飛行の検証

1. 同種の骨格・止まり姿・滑空・着地前を別々に集める。骨格図で支点を推定し、羽の外形を骨そのものと見なさない。写真の姿勢と視点を揃え、見えない部位は推定と明記する。
2. まず無彩色の横姿で、胸の最大厚、腹の下端、脚の付け根、尾の起点を照合。胸を残して後腹部を尾へ滑らかにつなぐ。腹の修正は後方に限定し、喉・くちばしを覆っていないか再確認。頭を回した姿勢でも首との段差を見る。
3. 色と立体を分ける。猛禽の目の下の暗色斑など、輪郭を変えない特徴は頭部表面の色で表現する。貼り付けた塊で模様を作らない。眼・くちばしの横顔と正面、羽の表裏、模様の滑りを拡大確認する。
4. 肩→肘→手首を分け、初列・次列風切と雨覆の重なりを、収納・開きかけ・全開で確認。肩一点の扇状回転や長さの伸縮だけで折り畳まない。翼端の遅れと尾の開閉を別に制御する。
5. 脚と足首、各指を別制御する。ハヤブサの滑空では足先を尾に沿わせ、着地前に足を前へ出して指を開く。足を消して格納を表現しない。止まり木や岩との接地、滑り、貫通も検査。脚を後方へ伸ばして飛ぶ種などに一律適用しない。
6. 同じ倍率・角度・動作時点で修正前後を並べる。止まり・飛行・着地の横比較に加え、顔と足先のアップ、背面からの翼、動作中の映像を残す。意図した寄りを除き翼端・尾の見切れを全フレームで検査する。再読込した編集モデルと外部レンダラーの見え方を区別し、配布物の版とハッシュを照合する。

観察例：[ハヤブサの骨格図](https://commons.wikimedia.org/wiki/File:FalcoPeregrinusSkeleton.jpg)・[RSPBの着地姿勢](https://www.rspb.org.uk/birds-and-wildlife/peregrine-falcon)・[米国魚類野生生物局の羽色解説](https://www.fws.gov/species/peregrine-falcon-falco-peregrinus)。参照写真を成果物に同梱する許可とは別。

## 毛のある尾と飛膜｜動物・獣人・マスコット

- **色の境界と形の境界を分ける。** 本来連続する尾を、楕円体の重ね合わせのまま仕上げない。腰の付け根から毛先まで一本の中心線を引き、弧長に沿って向きの連続した断面を並べる。幅・厚みを別々に補間し、付け根の接線、曲がりの内側の潰れ、毛先の段差を横と後ろから見る。色だけ違う先端や縞は頂点色・UVで同じ表面に載せ、白い玉が浮いたように見せない。
- **動作で形を変える。** 滑空するムササビ型の例では、待機時の弧から、離陸で後方へ伸びて薄くなる形へ移し、着地では体より少し遅れて弧へ戻す。尾全体の付け根回転だけに頼らない。モーフなら各姿勢の頂点順と断面数を揃え、途中の法線も確認。曲線・太さ・遅れは種とデザインに合わせ、別種に固定しない。
- **飛膜は腕の角度に連動。** 手首・脇腹の接続を保ち、収納・半開・展開の途中も検査。腕が円弧を描くときに端点の直線補間で隙間が出たら中間形状を足す。収納時は折り目、展開時は張り、特に背面での反転・体や鞄との貫通を見る。
- **納品前の確認。** 出力したモデルを読み直し、同倍率で静止横・背面・滑空横を並べる。周回と開閉・着地・ループの境界を動画で確認。毛先の見切れ、模様の滑り、途中の折れがあれば修正して再出力。モデルに収録した動き、撮影用の制御、物理演算の有無を区別して伝える。
