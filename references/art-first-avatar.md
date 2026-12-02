# Art-first Avatar Reconstruction — Viviからの全身試作

## 採用した制作工程

過去のModular 4頭身を候補Kとして再利用した。Viviの目の開口、表情用の口内、毛束の積層、手足の造形、スキニングを評価し、これらを保った状態で衣装と頭身を組み立てる方針を採用。Forge Gの原画再現性と、Viviの顔・髪のまとまりを並べて確認した。TripoSRの追加実験は実施していない。 [Modularの選定と再現](modular-avatar-m2.md) · [前回の部位別生成](neural-part-fitting.md)

1. 人体の大きな比率を先に整える。Kの頭部と表情メッシュを固定し、首から下の身幅・脚の長さ・足の間隔を手動で決めた高さ別プロファイルで変形する。身体の頂点と既存ボーンのレスト位置に同じプロファイルを適用した。4頭身は制作上の呼称として扱い、原画のシルエットIoUや厳密な頭身値は最適化していない。
2. 白いTシャツ、紺の短パン・縁、クロッグ、アホ毛だけをForge Gから取り出す。首、胸、腰、腕、足の位置へ合わせ、原画らしい服の大きな色面を保持。元パーツのウェイトをHumanoid名で照合し、Viviのリグへバインドする。アホ毛は頭ボーンに固定。形状を決めた後に、隠れる肌と衣装由来の模様を処理する。
3. 靴と脚の取り合い、肩と袖、裾と短パンを静止画で確認する。顔・髪と衣装の両方を変えると結果の原因が追いにくいため、既存の髪の面と顔の表情は固定する。MToonは両モデルの既存材質を再利用し、同じ照明下でClay・Unlitと比較した。

Blender Studioの人間による制作工程から、体型のブロックアウトを先行し、衣装の構造とシワを別に判断する流れを採用した。BlenderのData Transferはウェイト移植の比較対象とし、今回は同じHumanoid意味名を使えるため、近接面の再サンプリングを避けて元の衣装ウェイトを写した。CharacterStudioのカテゴリ互換性とCXP・Lidaの側背面検査は既存調査を利用。髪の比較では面の重なりと薄い端を優先し、HairMeshからの実装・資産転用はない。 [Blender Studioの人体・衣装工程](https://studio.blender.org/training/stylized-character-workflow/chapter/5d384eb4a5b8f5c2c32c8505/) · [Blender Data Transfer](https://docs.blender.org/manual/en/4.1/modeling/modifiers/modify/data_transfer.html) · [既存の制作資料と利用条件](external-research.md) · [CharacterStudio](modular-avatar-m1.md#外部資料と採用範囲) · [CXP](neural-3d-generation.md#cxp-character-forgeから持ち帰った工程)

## 候補と改善判断

| 候補 | 形状・外観 | 全身三角形 |
| --- | --- | ---: |
| Vivi | 未編集のCC0参考モデル。比較時にVRM 0.xの向きと表示縮尺を調整 | 25,834 |
| Forge G | アート寄せの比較元。目・衣装と頭部の直感的な一致、背面の丸い外殻 | 45,634 |
| K | 過去のModular候補。髪色と瞳、頭部比率を調整済み。ワンピースとブーツが残る | 25,834 |
| M | KにGの対象パーツを取り付けた初回版。腹・腰の突き抜けとブーツ柄が残ったため不採用 | 33,084 |
| M3 | 既存の体型と顔を使う採用候補。肌と衣装の干渉を減らし、裾と靴を再調整 | 31,239 |

M2では、服で覆われる胴の肌1,845面を除いた。脚の旧ブーツ柄・肌の模様が残る1,976面は、Viviの既存BODYテクスチャで使われている肌色の一画素周辺へUVを移した。左右に別色を貼らずに旧衣装柄を消せたが、脚の元の濃淡も弱くなった。袖の高さを腕ボーン基準にし、足の間隔を調整した。M3では裾を少し長く、深さとゆとりを増し、靴先の収まりを調整。前から見た服と素体の分離、旧ブーツ柄、全方向からの見え方を比較した。斜めと腕上げでは腰脇の一部がまだ隙間または重なりに見える。袖口や靴の完全な貫通スキャンは未実施。

M3ではVivi由来のまぶた・口・髪の層のまとまりと、Tシャツ／短パンの組み合わせが成立した。原画の半目と前髪、ピンクのインナーカラーは未再現で、アホ毛には既存の小さな束と追加した束が残る。一部の側面では靴の開口と肌の境目が目立つ。L（Vivi側の衣装と髪を全面編集）とN（原画の遮蔽付き多視点投影）は別候補として生成していない。M3はアニメ調の別解として比較提出。Forge Gの64点を置き換える総合点や、70点到達は未判定。

## 出力と検証

- M3はBlender 4.3.2、VRM Add-on 4.10.5、CPU 2コア相当で24.89秒。VRMは12,641,492バイト。顔3,150、Vivi髪11,676、身体と頭皮6,281、Tシャツ4,514、短パン848、靴3,824、アホ毛946三角形。初回Mは25.24秒。Kの元ビルドは16.17秒。
- 54のHumanoid割り当て、12の有効な表情バインド、顔の各プリミティブの41モーフがKと一致。GLBのインデックスで展開した顔／髪のUVはバイト精度で一致し、位置差の最大はそれぞれ約2.4e-7 m、7.7e-7 m。法線はBlenderの再輸出で最大約5.1e-4（成分差）。体型を変更したため体ボーンのレスト位置は意図的に変更している。最大ウェイト和誤差は8.94e-8。
- glTF Validator 2.0.0-dev.3.10でエラー0、旧素体のノーマルマップに対するタンジェント自動生成の警告14。初回のインポート由来の親ノード警告35件は、変換を持たないラッパー下のスキンメッシュだけをシーンルートに出して解消した。版を横断したビューア互換性は未検証。
- three-vrm 3.6.0 / three.js 0.180.0で読み込み、手足の複合ポーズ、両腕上げ、笑顔、瞬き、母音「あ」、瞬きと「あ」の同時表示を静止画で確認。既存Kと同様、VRM 0.x由来の髪物理は移行していない。CPU上のMToon・Clay・Unlit・ワイヤーの撮影では各モデルを同じ表示身長とカメラ条件に揃えた。原画とは姿勢が完全に一致しない。SDユニティちゃん・SDトーコちゃんは前回のWorkbenchレンダーで形状の基準として確認できる。今回のMToon比較とは別収録。

### 利用条件

Viviはpixiv公認の旧ベータ版CC0。元のVRMは改変せず、Kを中間データとして使った。Forge Gの衣装・アホ毛は既存実験の出力を再利用した。新しいVRMの利用条件はGの実験元と同等の設定とし、ViviのCC0表記を合成作品全体のメタデータに継承していない。原画は所有者提供、既存の素材が持つ条件を継承する。SDユニティちゃん・SDトーコちゃんは比較用、クレジットは© UTJ/UCL。パーツ転用はない。 [Viviの個別CC0表記](https://vroid.pixiv.help/hc/ja/articles/900000088126) · [参考モデルの条件](anime-mesh-architecture.md) · [原画の来歴](../examples/fixtures/blonde-red-eyes/README.md)

## Bindings and hair lining

A trim can have its own skinned mesh. Painting a lower shirt opening while leaving the original binding in place produced a second collar. Identify all surfaces in a profile view before changing the texture. Mark the seam in the garment's UV chart, sample XYZ for each point with `scripts/registered_surface.py`, and offset the actual binding a small distance along its supporting surface. The sampler uses barycentric interpolation on the indexed triangles. It rejects missing points and stacked charts that resolve to different positions. Keep the binding weights where the new seam still follows the same bones. Inspect a raised shoulder and a head turn.

For a bob, review the gold outer panels, darker lining and backing independently. A smooth backing extended to the tips can leave a flat band across the entire nape. Register the lower contour and pigment from a rear drawing at the crown, neck and widest point. Give the backing clearance above selected tips, and use distinct padded UV islands for the backing and separate locks. Keep lighting and the camera fixed while comparing how the overlap reads in profile and at the rear. A single character supplied evidence for this treatment. Re-register the view for another character.

Render the exported VRM in the independent viewer at portrait and full-body sizes. Preserve material alpha in the Unlit and Clay controls. A patch that follows the character in Unlit is a texture suspect. A gap visible in Clay warrants a surface and weights inspection. On one sleeve, front-view projection sampled a neighboring contour that became a spot in profile. Local painted compression folds held up better through elbow flexion. Record the discarded frame and the corrected frame privately.

## 再現

前回手順でKの `output/modular-select-4/stylized-avatar.vrm`、Gの `output/anime-mesh-review/G/stylized-avatar.vrm` を用意する。 `addon_dir` はVRM Add-on 4.10.5の展開先、`vivi` は [旧ベータVivi](modular-avatar-m1.md#外部資料と採用範囲) の固定配布ファイル。下記は [設定JSON](../examples/experiments/art-first-four-head.json) を基に初回Mと最終M3を生成する。初回Mは当時の造形差分を再現し、現行の書き出し時にルートノードを正規化する。

```bash
root=output/art-first
mkdir -p "$root"/{G,K,Vivi,M3-poses}
cp output/modular-select-4/stylized-avatar.vrm "$root/K/"
cp output/anime-mesh-review/G/stylized-avatar.vrm "$root/G/"
cp "$vivi" "$root/Vivi/stylized-avatar.vrm"
blender -b -t 2 --offline-mode --python-exit-code 1 -P scripts/art_first_avatar.py -- \
  "$addon_dir" "$root/K/stylized-avatar.vrm" "$root/G/stylized-avatar.vrm" \
  examples/experiments/art-first-four-head.json "$root/M3"
python - "$root/initial-config.json" <<'PYCFG'
import json, sys
from pathlib import Path
settings = json.loads(Path("examples/experiments/art-first-four-head.json").read_text())
settings.pop("covered_torso")
settings.pop("sleeve_height_scale")
settings["body_profile"][0][2] = settings["body_profile"][1][2] = 1.20
settings["width_scale"]["shirt"] = settings["depth_scale"]["shirt"] = 0.94
settings["depth_scale"]["shoes"] = 0.90
settings.update(shoe_height_scale=0.76, tuft_offset=[0.025, 0.028], shirt_hem_drop=0)
Path(sys.argv[1]).write_text(json.dumps(settings))
PYCFG
blender -b -t 2 --offline-mode --python-exit-code 1 -P scripts/art_first_avatar.py -- \
  "$addon_dir" "$root/K/stylized-avatar.vrm" "$root/G/stylized-avatar.vrm" \
  "$root/initial-config.json" "$root/M"
cp "$root/M3/stylized-avatar.vrm" "$root/M3-poses/"
for variant in Vivi G K M M3; do
  printf '%s\n' '{"reference_only":true,"npr_review":true,"anime_mesh_review":true,"art_first_review":true}' \
    > "$root/$variant/stylized-export.json"
  node scripts/paper_viewer/verify.mjs "$root/$variant" --stylized --stills
done
printf '%s\n' '{"reference_only":true,"modular_review":true,"art_first_poses":true}' \
  > "$root/M3-poses/stylized-export.json"
node scripts/paper_viewer/verify.mjs "$root/M3-poses" --stylized --stills
python scripts/art_first_review.py "$root" examples/fixtures/blonde-red-eyes/views-4heads.json output/art-first-review
PYTHONPATH=scripts python -m unittest discover -s tests
```

レンダリングは静止画のみ。

## 半目のポートレートを原画と比較する

1. 正面と斜めの顔を、同一の正投影カメラ・ポーズ・背景・露出で保存する。原画は別列に置く。Unlitでも残るまつ毛の段差は、輪郭線を細くする前に、まつ毛のアルファを原寸で調べる。
2. 目の開口、上まつ毛、虹彩の可視範囲を別々に評価する。今回、虹彩テクスチャの明点が通常のまぶたに隠れた。通常顔をレンダリングして見える範囲に置き、驚き、瞬き、片目ずつのウインクで再確認する。赤目のモデルでは目ごとに固定した小領域の赤色画素も閉眼の補助検査に使えた。別の配色、カメラには領域と色判定を設定し直す。
3. 表情付きの顔を変形するときは、各モーフの変形後の点にも同じ写像を適用して、新しい基底との差を保存する。今回はまつ毛の線を既存のまぶたのUV上に引き直し、閉眼と左右のウインクの追従を確認した。
4. 金髪の外側と着色した内髪を塗り分けるときは、背面と横から内髪の露出も調べる。今回、内髪のアトラス全体を着色した案では頭頂にピンクが出た。毛束のUVと別のUV島を使う裏面を分け、束の実際の高さと重なりを参照して修正した。
5. 形状だけ、塗りだけ、統合の三候補を残し、顔アップの選択を全身表示と表情一覧で再検査する。色の差、アトラス番地、変形量、目の検査座標は個別モデルに属する。

## 原画の視線と前髪の重なりを検証する

- 顔の正面図を基準モデルの両虹彩中心に平行移動・等方拡大で合わせ、同じ枠を新候補にも使う。候補ごとの位置合わせは目の移動まで消してしまう。原画の横顔・斜め図は独立した作画として併記し、無理に重ねない。
- 半目の強さを決めるときは、まぶたの傾きと、見えている虹彩の高さ・幅を別々に測る。今回の赤目では、固定領域から色で抽出した最大連結成分の外接矩形が使えた。髪の遮蔽、色、光源で値は変わるので、眼球自体の縦横比や魅力の得点に換算しない。
- 通常顔を開き直したら閉眼の終端形状を復元する。片目のウインクを補償するときは対象の側だけを変形し、反対の目が通常顔のままかを固定カメラで比較する。前髪も同時に変えた場合、目尻の線が途中で消えたら、Unlitと斜めから毛先の遮蔽を確認する。
- 原画に沿う前髪は、根元・曲がり・毛先の中心線と断面幅を先に決め、表面の反射をUVに沿わせる。頭頂の明部を原画から拾う際は、顔やアクセサリーをマスクする。前髪を短くした影響は目元だけでなく、こめかみ、側面の厚み、振り向いたときの内髪にも現れる。
