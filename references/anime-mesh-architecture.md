# アニメ調の毛束と面構成

## 今回の判断

前髪の試作Gを、目・顔・衣装・リグを固定した比較候補として残す。前髪の端と断面は明確に薄くなり、根元から毛先までの面の向きが読みやすくなった。後頭部の丸みと、原画より弱い毛流れは残る。全身の標準モデルはFのままとする。

後頭部も置き換えたHは、Fより襟足のシルエットに尖りが出た。斜め後ろでは根元が横一列に見え、側面では外殻と毛束の隙間が出る。後頭部の浅い面がヘルメット状に見える問題も残ったため採用を見送る。原画のピンクの差し色は既存レイヤーを維持しており、内側面の専用UVへ移す方法はこの比較で検証していない。商用品質と従来の100点基準の総合点は人のレビュー待ち。方式I（既存メッシュ変形）とJ（既存メッシュと面生成の統合）は今回未実装。

## 実物から観察した面構成

Blender 4.3.2に読み込んだ同じデータから三角形数、UV、法線、面の頂点数、隣接面の角度を計測した。Reference Structureは同じWorkbenchのライティング、正面斜め45°、全高に対する同じカメラ比率で描画した。Mesh Sectionsは選択した髪領域の上端から40%・66%の水平断面を、各モデルの髪の幅で正規化。選んだ面、横幅と奥行き、髪型がモデルごとに異なるため、同一の毛束やランドマークを切っているわけではない。境界辺数はUV・法線・マテリアルで分割された入力頂点の影響を受ける。穴の検出には使っていない。

| モデル | 全体の三角形 | 主な部位の三角形 |
| --- | ---: | --- |
| SDユニティちゃん 3.1 Generic | 8,191 | 前髪オブジェクト 628＋143、頭部オブジェクト 2,084（髪材質 1,204）、顔 1,730、目 76、身体・衣服 3,530 |
| SDトーコちゃん 1.1.0 夏服 | 8,397 | 髪 3,335、顔 1,766、目 76、身体・衣服 3,220 |
| Forge F（fb08a88） | 48,014 | 髪 23,198（後頭部外殻 9,180）、顔の外殻 8,170、残りは表情パーツ、身体、衣装等 |
| Vivi（前回実測） | 25,834 | 顔 3,150、髪 11,676、身体 11,008 |
| pixiv参考VRM（前回実測） | 36,470 | 顔 7,056、髪 16,600、身体 12,814 |

- SDユニティちゃんでは前髪から頬に向かう面が束の外周をつくり、毛先につながる長い辺が少ない面でも方向を読ませる。顔の頭頂から後頭部への面は比較的大きい。前髪2オブジェクトの隣接面角度中央値は9.07°と10.36°。
- トーコちゃんの髪は独立した塊が頭頂から分岐し、前髪と後ろの束が重なる。髪オブジェクトの隣接面角度中央値は21.87°。全モデルで四角面2,932・三角面2,530・五角面1。インポート後の状態で、作者の元データの面数は未確認。
- Forge Fの中央前髪は中央値2.90°、後頭部の外殻は2.72°。後頭部の密な外周の中で細かく方向が変わる一方、Clayでは外周が固まりに見え、内側の溝の本数に対して輪郭の変化は少ない。この差から、均等な分割を増やすより先に、束の境界・端・面の向きを決める方針とした。角度の値自体を品質目標にはしない。
- 参考FBXとForgeでUVとカスタム法線フラグを確認。FBXのUnity向けシェーダー情報の一部はBlenderの読み込み対象外。テクスチャ内の描線、法線の制作工程、MToonへの変換は未評価。

SDユニティちゃんとSDトーコちゃんは **© UTJ/UCL**。公式パッケージのFBXはローカルで構造解析と静止画比較に使用し、ForgeのVRMへメッシュ・素材を取り込んでいない。参考モデルの元ファイルは配布物に含めない。元ファイルのSHA-256は Generic FBX が `e6b024057afeeb9fa5d24dd0aa2446e2eefa1004f61c94b085a75b680faaa792`、夏服FBXが `96ad31223833fca4ac6b90b30aacf24649591437ace73aff84898439b190b14c`。Viviとpixiv参考VRMの利用条件は前回の記録を参照。 [公式SDユニティちゃん](https://unity3d.jp/unity-chan_contents/releaseNote.php?id=SDUnityChan&lang=en) · [公式SDトーコちゃん](https://unity3d.jp/unity-chan_contents/releaseNote.php?id=SD_Toko) · [UCL](https://unity3d.jp/unity-chan_contents/license.php?lang=en) · [前回のNPRベンチマーク](npr-benchmark.md)

## 試作の手順

1. 固定した顔に合わせ、既存の前髪の中心線、額からの距離、毛先位置を使う。幅と奥行きの曲線も固定し、断面だけを大きく変える。
2. Gでは中央と両側の代表毛束を、浅い稜線、2つの薄い縁、裏面を持つ8点断面でつなぐ。Hではさらに横髪の一部に裏面が浅い押し出し断面を適用し、側面・背面の輪郭で補正された包絡線に沿って後頭部に9枚の面を置く。頭頂の下地は残し、襟足の長さと横方向の流れをガイドJSONで変える。
3. 断面を閉じ、既存の毛流れ方向のUVアトラス、頭部ウェイト、VRMエクスポートを使う。同じF材質プロファイルを適用する。ワイヤー、Clay、Unlit、MToonで正面・斜め・側面・背面を見比べる。
4. 複数の毛束を後頭部に置く場合は、正面の面だけで判断せず、横から根元の重なりと裾の隙間を確認する。Hの棄却理由を次の設計条件にし、根元を生え際から分岐させ、外殻と接続する面を付ける局所試作から始める。

独自の8点断面は既存の制作手順を参考にし、第三者コードの移植は行っていない。HairMeshは面接続を検討する資料として参照（コミット `3b8e9fe634a7994dfbf68b31c348672401531625`、GPL-3.0）。Blender Studioとアーティストの手順から、輪郭・分割・面の張り方を先行する工程を採用。VRM Add-on 4.10.5は既存の検証済み環境を使用。 [Blender Studio](https://studio.blender.org/training/stylized-character-workflow/) · [Flat Modeling Anime/Toon Hair](https://blenderartists.org/t/flat-modeling-anime-toon-hair/1204349) · [HairMesh](https://github.com/riel-gab/hairmesh/tree/3b8e9fe634a7994dfbf68b31c348672401531625) · [MToon 1.0](https://github.com/vrm-c/vrm-specification/tree/master/specification/VRMC_materials_mtoon-1.0)

## 技術検証

| 比較候補 | 全体 | 髪 | 後頭部の外殻など | VRMのバイト数 |
| --- | ---: | ---: | ---: | ---: |
| F | 48,014 | 23,198 | 9,180 | 2,461,832 |
| G | 45,634 | 20,818 | 9,180 | 2,369,492 |
| H | 35,378 | 10,562 | 下地1,436＋独立面828 | 2,370,896 |

Fの中央前髪1,046三角形がGでは172。これはデシメートによる変更ではなく断面と配分の変更。HはGより形状密度が低いが、個別のUVアトラス素材が増えるためVRM容量はほぼ同じ。GLBの元画像サイズ等もファイル容量に影響する。

- glTF Validator 2.0.0-dev.3.10。F・G・Hは全てエラー0・警告0。未認識拡張の情報メッセージは別扱い。
- 非髪メッシュの頂点、インデックス、法線、UV、ウェイトとモーフのエクスポート値がFと同一。Humanoidの割り当て49、ボーンの変換・逆バインド行列、表情割り当ても同一。最大ウェイト和誤差は約4.8e-8。
- Gをthree-vrm 3.6.0 / three.js 0.180.0（Chromium / SwiftShader）に読み込み、肩、肘、膝、首、握り、手首、アホ毛の変位と初期位置への復帰を計測。瞬きと5母音は静止画で確認。Hはニュートラルの静止画と構造検証まで。
- 髪の自己交差の全探索、視点外の遮蔽の定量化、Spring Boneの自動物理検証、衣装の全面改善、別の頭身での汎用性は未評価。今回のコマンドは静止画のみ。

実測の再生成時間はG 9.66秒、H 9.32秒。PNG前処理からVRM出力までの壁時計時間で、静止画描画は別。2回連続ビルドの子プロセス最大RSSは約511 MiB。再生成の結果、両候補ともGLBのBINチャンクは同一。JSONの差分はアドオンが各ボーンに振る内部UUIDだけだった。

## 再現コマンド

作業ディレクトリはリポジトリのルート。Blender 4.3.2、VRM Add-on 4.10.5の検証済みZIP、展開済みアドオンディレクトリ、Pillow、Nodeとviewer依存、Chromiumを使用。シェル変数 `addon_zip`、`addon_dir`、`sd_fbx`、`toko_fbx` にそれぞれ実ファイルを指定する。Fが手元にない場合は前回のNPRベンチマークのprepareで同じFを再生成する。

```bash
fixture=examples/fixtures/blonde-red-eyes
review=output/anime-mesh-review
for candidate in G H; do
  options=()
  if [[ $candidate == H ]]; then
    options=(--surface-guides "$fixture/hair-surface-4heads.json")
  fi
  bash scripts/run_stylized_vrm.sh "$addon_zip" "output/anime-architecture-$candidate" \
    --budget 30000 --style mtoon --uv-atlas --lens-locks --fit-front-face \
    --facial-flow-detail --refine-hair --rear-hair-pigment --reference-finish \
    --anime-head --views "$fixture/views-4heads.json" \
    --mesh-architecture "$candidate" "${options[@]}" --export-only
done

python scripts/anime_mesh_review.py prepare "$review" \
  output/npr-benchmark/F/stylized-avatar.vrm \
  output/anime-architecture-G/stylized-avatar.vrm \
  output/anime-architecture-H/stylized-avatar.vrm

probe() {
  LIBGL_ALWAYS_SOFTWARE=1 blender -b --offline-mode --python-exit-code 1 -t 2 \
    -P scripts/anime_mesh_probe.py -- "$addon_dir" "$@"
}
probe "$sd_fbx" "$review/UnityChan" unity --wire
probe "$toko_fbx" "$review/Toko" toko --wire
for candidate in F G H; do
  wire=()
  if [[ $candidate == F ]]; then wire=(--wire); fi
  probe "$review/$candidate/stylized-avatar.vrm" "$review/$candidate" forge "${wire[@]}"
  node scripts/paper_viewer/verify.mjs "$review/$candidate" --stylized --stills
done
python scripts/anime_mesh_review.py sheets "$review" output/anime-mesh-delivery "$fixture/views-4heads.json"

mkdir -p "$review/pose-G"
cp "$review/G/stylized-avatar.vrm" "$review/pose-G/"
cp output/anime-architecture-G/stylized-export.json "$review/pose-G/"
node scripts/paper_viewer/verify.mjs "$review/pose-G" --stylized --stills
PYTHONPATH=scripts python -m unittest discover -s tests
```

`structure.json` に部位別の計測値と非髪・リグの照合結果を保存する。各候補のディレクトリに `gltf-validator.json` があれば、その結果も統合する。生成実装は既存の4頭身バックエンド上で検証した。断面生成の入力は寸法とガイドだけだが、別の素体での動作確認は必要。
