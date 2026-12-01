# アニメ調表現のベンチマーク

## 合格基準と結論

原画をデザインの基準とし、既存の3Dモデルを面構成、輪郭、色面、髪の重なりの基準にする。原画への一致と3Dとしての自然さは個別に見る。今回は最新4頭身の形状を固定し、材質だけでどこまで改善できるかを検証した。

- **デザイン再現性**。A〜Fで形状、目の位置、衣装と髪の配置を固定。Bは原画に近い平坦さを出せる。Fは陰影の読みやすさを保ったが、原画ほど各毛束の輪郭が明快にはならない。
- **アニメ調の見え方**。照明を変えると両モデルに白飛びが出た。一方、同じForge設定のままでもViviとpixivサンプルには髪の細い縁や目のくぼみが見える。Clayでも既存モデルの毛束の端は薄く、Forgeの後頭部には幅広い丸面が残る。材質とレンダラーで色・線を調整できる範囲と、造形に戻るべき範囲を分けられた。
- **技術品質**。Fの差分は材質JSONと追加のPNG領域。48,014三角形、24,947 POSITIONアクセサ要素、スキン・メッシュ・ノード・VRM拡張と元のバイナリはAと同一。2,117,820→2,461,832バイト。three-vrmで首・肩・肘・膝・手首・指・アホ毛の動作、瞬き、5母音を確認。glTF ValidatorはA〜F全てエラー・警告0。

従来の100点基準（原画20、顔20、髪15、質感10、身体と衣装10、多視点10、動作10、配分5）を維持する。今回は比較材料を提出し、魅力や商用品質の総合点は人間のレビュー待ちとする。

## 参考資産と利用条件

| モデル | 取得・解析と判断 | 利用条件 |
| --- | --- | --- |
| Vivi、pixiv | 元のVRM 0.xをthree-vrmで直接表示。25,834三角形、18,338 POSITION要素。顔3,150、髪11,676、身体11,008。髪はUVの濃淡と端の細い輪郭を併用。 | pixivの旧ベータ個別資料と内部メタデータでCC0。25k程度の参照に適する。今回、素材の転用は行っていない。 [公式CC0](https://vroid.pixiv.help/hc/ja/articles/900000088126) · [取得元](https://github.com/madjin/vrm-samples/blob/e16eb187100149a315ad92c3c9968f1d5baa6c7d/vroid/beta/Vivi.vrm) |
| VRM1 Constraint Twist Sample、© 2022 pixiv Inc. | 変更なしのVRM 1.0、36,470三角形、24,951 POSITION要素、13 MToon材質。髪16,600、顔7,056、身体12,814。後ろ髪の段、毛流れに沿った艶、顔を囲う薄い毛先が比較点。 | VRM Public License 1.0。元ファイルの記載上、商用・再配布可。今回はレビュー画像だけ掲載。 [公式配布・条件](https://github.com/vrm-c/vrm-specification/tree/94e82dd346fa6cf0337c4421728640e5252dd38e/samples/VRM1_Constraint_Twist_Sample) |
| SDユニティちゃん 3.1、© UTJ/UCL | 公式パッケージを取得。Humanoid版FBXはBlender 4.3.2で読み込み時にエラー。Generic版を構造解析・Clay描画し8,191三角形。少ない面で頭の丸みと前髪の薄い端を共存。 | UCL。比較画像には© UTJ/UCLを表示。元素材は同梱せず、Forgeへの再利用も行っていない。 [公式配布](https://unity3d.jp/unity-chan_contents/releaseNote.php?id=SDUnityChan&lang=en) · [UCL](https://unity3d.jp/unity-chan_contents/license.php?lang=en) |
| SDトーコちゃん 1.1.0 夏服、© UTJ/UCL | 公式パッケージの夏服FBXを解析・Clay描画、8,397三角形。顔側26モーフ。髪は太い流れでも根元から先端まで面の向きが変化する。 | 同梱UCL 2.02に従い、比較画像に© UTJ/UCLを表示。素材の同梱・パーツ転用はなし。 [公式配布](https://unity3d.jp/unity-chan_contents/releaseNote.php?id=SD_Toko) |
| ロイドちゃん | BOOTHの配布元プレビューのみ確認。無料版をベンチマーク素材として取り込んでいない。 | 個人利用・配信可。無料版の改変、再配布、商用利用には制約があり、商業案件は要相談。 [配布元の利用条件](https://booth.pm/ja/items/8117808) |

ViviのMToon 1.0材質数が0なのはVRM 0.xとして配布され、旧VRMの材質をthree-vrmで表示しているため。上記の3Dモデルには異なる頭身と衣装がある。デザインの違いは品質点に混ぜない。公式UnityパッケージのSHA-256はSDが `9989064e7b761b6c534c435a68cca2899d2e419a6bb185d2f80790c93c8afbc7`、トーコが `feaad6db5d5355ef7a1ee107738e10a7ed125d8854caac044f5e1330a54db25c`。頂点の数え方はGLBでは共有アクセサを重複集計せず、FBXではインポート後のメッシュを数えた。元モデルのカスタム法線の作成方法はファイルから確定できていない。

## 比較と有望な候補

| 候補 | 変更と結果 |
| --- | --- |
| A | 既存VRMをバイト単位で維持。照明で前髪と頬の丸みが強く出る。 |
| B | 同じ色テクスチャでUnlit。連続した陰影が減って原画寄りに見える一方、側面の色面が平たくなり、髪のグラデーションや重なりが弱い。 |
| C | MToonのシフト・トゥーニー係数と部位別の影色を調整。照明との境界の出方を制御できるが、小さな色差にとどまった。 |
| D | 頬、髪、衣服ごとに線幅、色、明暗影響を調整。輪郭の読みやすさが少し改善。髪や服の内部描線を追加する試験は未実施。 |
| E | 髪のUV画像の急な色差だけ少しぼかす。塗りの重複感は弱くなるが、毛先や面の構成は固定。法線の編集・転送は未実施。 |
| F | C+D+E。標準MToonで扱える範囲の比較候補。目と髪の線が残り、陰影の変化は小さい。全面的な置換はレビュー後に判断する。 |

## レンダラー比較

Forgeはthree-vrm 3.6.0 / three.js 0.180.0。出力sRGB、NeutralToneMapping、半球光、平行光2灯、WebGLのアンチエイリアスを使用。中立光の列では色とリム光を変更し、トーンマッピングを無効化した。この列は別ビューアではなく、同一実装での設定比較。Forge標準とこの列で一因ずつ切り分けてはいない。

Blender 4.3.2／VRM Add-on 4.10.5のEEVEEで、Aとpixivサンプルを再エクスポートせず読み込んだ。カメラの方位と首から頭頂までの画角を合わせ、Blender側はStandard色変換、面光源と環境光を使用。影・ライト・トーンマッピングが実装間で完全一致しないため、同じモデルがどう見えるかの比較。各レンダラーのテクスチャ補間だけを固定・計測する試験、別のthree-vrm以外のスタンドアロンビューア、Unity上の作者設定を再現した比較は未実施。UnityのFBXはWorkbenchのClayであり、Unityのシェーダーを変換していない。

## NPR資料と実装境界

- MToon 1.0の `shadeColorFactor`、`shadingShiftFactor`、`shadingToonyFactor`、`outlineWidthMode`、`outlineWidthFactor`、`outlineLightingMixFactor` は標準候補に使った。UVの色とマテリアル制御を別に比較した。 [MToon 1.0](https://github.com/vrm-c/vrm-specification/tree/94e82dd346fa6cf0337c4421728640e5252dd38e/specification/VRMC_materials_mtoon-1.0)
- Unity Toon Shaderは複数段影とStep/Feather・リム・アウトラインを提供。コードはUnity Companion License、キャラクター資産は別条件。今回のVRMへの移植はなし。 [ソース](https://github.com/Unity-Technologies/com.unity.toonshader/tree/a04621d8ea682de3a0ae760c12e150d76430992d)
- UnityGenshinToonShader（MIT）とURP_Toon（MIT、UnityChan資産はUCL）はSDFの顔影とライト方向を使える。後者はスクリーン空間の前髪影マスクも記載。これらの制御はMToonの部位別影色だけでは同等にならない。独自の顔影、法線転送、髪の影マスクは未検証。 [Genshin](https://github.com/kaze-mio/UnityGenshinToonShader/tree/af8f00c7a0cac455b308238576b344df7ed1cc1f) · [URP Toon](https://github.com/ChiliMilk/URP_Toon/tree/1a44450dc19c653c4f213a7c5ca6b0d6640976ee)

## 再生成

`$base` は `output/fourhead-anime-v2/stylized-avatar.vrm`、`$vivi` と `$pixiv` は上の出典から取得した元VRM。Blenderでの比較には公式パッケージから抽出したFBXを渡す。主観比較の後に、Fを全身試験へ進めた。

```bash
root=output/npr-benchmark
python scripts/npr_benchmark.py prepare "$root" "$base" --ref Vivi "$vivi" --ref Pixiv "$pixiv"
for name in A B C D E F Vivi Pixiv; do
  node scripts/paper_viewer/verify.mjs "$root/$name" --stylized --stills
done
for name in A Pixiv; do
  LIBGL_ALWAYS_SOFTWARE=1 blender -b -t 3 --offline-mode --python-exit-code 1 \
    --python scripts/npr_blender_reference.py -- "$addon_dir" "$root/$name/stylized-avatar.vrm" "$root/$name"
done
# Repeat --fbx for UnityChan and Toko with the authorized source FBX files.
python scripts/npr_benchmark.py sheets "$root" output/npr-review \
  examples/fixtures/blonde-red-eyes/blonde-red-eyes-4heads.png --ref Vivi --ref Pixiv
```

Fの動画は [SNSデモの動作・音声基盤](sns-vrm-demo.md) にFを入力し、同じマニフェストと音声タイムラインを使用した。元参考モデル・素材はGitや提出ZIPに含めない。

## 目元と毛束を同条件で比較する手順

three-vrm の MToon で正面と斜めの顔を固定し、元版、テクスチャのみ、法線のみ、材質のみ、組み合わせ、形状変更を並べる。アウトライン無効と Unlit も同じカメラで撮る。全身で線が潰れるか、閉眼で線が二重になるかを別途確認する。

- 今回の正面 540×720 では、元版から RGB のいずれかが 8/255 を超えて変化した画素はテクスチャのみで 4,287、法線のみで 179、材質のみで 723 だった。後二者はアウトラインを外すと、この閾値を超える画素がなかった。数は作用範囲の目安であり、見栄えの点数には使えない。
- 明るい反射を外髪の UV 島ごとに置くと、頭を横切る一続きの帯を分けられた。頭頂と襟足は同じアトラスでも重なり方が異なるため、正面で採用した描線を背面でも点検する。
- 半目ではアルファ編集で上まつ毛の線幅を変えられた。外眼角の位置と上下まぶたの間隔は形状で調整した。非線形な編集は表情の終点にも適用し、新しい基底との差からモーフ変位を取り直す。片目だけの閉眼と驚きで左右を見比べる。
- 袖のふくらみはまず肘を曲げた輪郭で評価し、表面に残す小さい折れ線を選ぶ。肌色の露出検査は見える貫通の補助指標に限られる。背面や複合姿勢のレンダーも残す。

## MToonの影・線と表情の併用試験

影マップは線形R、輪郭幅マップは線形Gを使う。影側は「法線と光の内積＋材質のshift＋R×scale」にtoonyで幅を決めたランプを適用する。輪郭側は頂点で幅を乗算する。細かい輪郭マスクは毛束の頂点間隔より小さくすると取りこぼす。three-vrm 3.6.0の実装とロード後の材質を照合すると、影マップは `srgb`、輪郭は色空間指定なしだった。この版を含めて扱う際は別の画像・texture indexにし、特定ビューア向けの逆ガンマを原本へ焼き込まず、正規の線形マスクを保つ。[MToon仕様](https://github.com/vrm-c/vrm-specification/tree/master/specification/VRMC_materials_mtoon-1.0) ・ [three-vrm](https://github.com/pixiv/three-vrm)

- 露出・カメラ・姿勢を固定して正面・左・右・上・後・弱光・拡散光の7条件を撮った。試験個体では、影だけの変更で8階調を超えて変わる画素が上方光で13,493、拡散中心の配信光で0だった。1枚の正面画像でマップ全体の効き方を判断しない。
- 怒りと閉眼を個別に通過しても、足し合わせると開眼モーフが瞬きを打ち消すことがある。通常閉眼を対照に、怒りを固定して瞬きを0・0.5・1で撮る。今回は眉と口の既存ターゲットへ怒りを再バインドし、完全閉眼時の眼部の赤い画素が1,200から0になった。笑顔がすでに閉眼を持つ場合の `overrideBlink=blend` は別に試し、強い笑顔と瞬きを重ねて線が消えないか確認する。[Expression仕様](https://github.com/vrm-c/vrm-specification/blob/master/specification/VRMC_vrm-1.0/expressions.ja.md)
- 同じVRMAを版ごとにロードし、正規化したHumanoidへリターゲットして指定秒の静止画を比較した。2秒・6回転トラックで手振り、手首、首と背骨を確認できた。表情の合成と個別指の細かな検査は独立した固定姿勢も使う。[VRM Animation](https://vrm.dev/vrma/)
