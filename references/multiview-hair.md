# 多視点の髪造形チェックポイント

入力は4頭身の正面・側面・背面PNGと、手で配置した冠・足元・髪裾の目印。入力画像はそのまま保存し、髪の比較には別途α200以上のマスクを出力した。側面と背面は冠から足元までの縦尺度を正面に合わせた。尺度係数はそれぞれ1.00468と1.00602。髪裾の残差は正面の全高比0.633%と0.614%。このチェックは縦方向を対象とし、厳密な正投影や頭部全体の対応点を保証するものではない。横から見た奥行き軸は側面図の近似。つむじ、遮蔽された根元、毛束の中心線・重なり順は自動抽出せず、既存の造形と比較資料に基づく推定を維持した。

## 候補の評価

| 候補 | 内容 | 観察 |
| --- | --- | --- |
| A | 保存済みの現行VRM | 顔のデザインとアホ毛を比較する基準。背面の大きな面と均一な毛束が残る。 |
| B | レンズ状毛束の厚みを先端寄りで軽減 | 前髪・横髪の厚みの変化を確認。後頭部は変化しない。 |
| D | B＋側面の後方奥行きと背面の幅で外殻を補正 | 側面で後頭部から襟足までの丸みが変わる。背面の見え方は外殻が支配的。 |
| D2 | D＋背面から毛流れの濃淡をUVへ転写 | 硬い色選択により、細い線とマスクの境界がまだらになるため不採用。 |
| D3 | D2の転写を連続な色・α・法線の重みとUVぼかしに変更 | まだらが抑えられ、側面の形状と穏やかな背面の毛流れが両立。今回の候補として保存。 |

C（全面的なスプライン再構築）とE（外部モデルに基づく形状生成）は実装していない。現方式にはスプライン補間の可変断面と独立毛束があるため、比較の変数を絞った。既存のCC0参考モデルViviの比較画像では内側に連続する細い流れ、境界では独立する薄い毛先が確認できる。以前の形状・UV・ライセンス調査を再利用し、外部モデルのメッシュやコードを候補VRMに流用していない。[外部技術とViviの出典](external-research.md)

D3はまだ頭頂から後頭部が単一の大きな外殻に見える。原画の襟足の小さな段差や、部位ごとに向きが分かれる束の再現には至っていない。転写は暖色の髪を対象とする試作で、色の異なる髪型では検証していない。顔・身体を固定する比較であり、標準MToonと、髪だけをClay／Unlitへ切り替えた画像を出力した。比較映像は同一のカメラとポーズ列で、360°回転の後に首振りと3本のアホ毛ボーンの手動変形を撮影した。撮影12fpsの画像を1080×1920／30fpsへ変換。自動の揺れ物物理としての検証は別工程。

候補は全て全身45,966三角形、髪23,198、外殻9,180。現行VRMは1,976,040バイト、D3は1,985,092バイト。D3のVRMと監査用メタデータを書き出すまで約9.6秒（CPU、Blender 4.3.2、VRM Add-on 4.10.5）。その直後のサンドボックス内localhost描画が拒否されたため、ローカルリスナーを許可した個別コマンドでthree-vrm描画を再実行した。69個の髪以外のメッシュはインデックス、属性、モーフのバイト列が現行と一致。glTF ValidatorはD3でエラー・警告0。動画の非可視面の定量化、ポリゴン削減、入力アブレーションは今回保留した。

## 再現と再開

作業ベースは `codex/anime-vrm-quality` の `568a282`。現行Aは頭部修正版の `output/anime-face-flow/{stylized-avatar.vrm,stylized-export.json}` を再利用する。BとD3の生成条件は以下。Dの再現はD3のオプションから `--rear-hair-pigment` を外す。D2は破棄候補で、比較結果のみ保存した。

```bash
common=(--budget 30000 --lens-locks --uv-atlas --style mtoon --fit-front-face --facial-flow-detail --refine-hair)
views=examples/fixtures/blonde-red-eyes/views-4heads.json
mkdir -p output/hair-multiview-A
cp output/anime-face-flow/{stylized-avatar.vrm,stylized-export.json} output/hair-multiview-A/
bash scripts/run_stylized_vrm.sh "$addon" output/hair-multiview-B "${common[@]}" --stills
bash scripts/run_stylized_vrm.sh "$addon" output/hair-multiview-D3 "${common[@]}" --views "$views" --rear-hair-pigment --stills
node scripts/paper_viewer/verify.mjs output/hair-multiview-B --stylized --hair-study --stills
for c in A D3; do node scripts/paper_viewer/verify.mjs "output/hair-multiview-$c" --stylized --hair-study; done
python scripts/hair_study_report.py output output/hair-multiview-review "$views" --reference output/external-head-study/R-vivi --video
PYTHONPATH=scripts python -m unittest discover -s tests
```

次は背面図の毛先の高さと根元を少数の点で注釈し、外殻を覆う薄い独立毛束を少数追加する。D3の背面、側面、45°を比較基準にし、先端の段差と頭頂の継ぎ目が改善するかを先に見る。同程度の比較を2〜3回繰り返し改善が止まった場合は、同一カメラのクレイ・色・回転と再現コマンドを保存し、専門評価または幾何設計に適したモデルへの切り替えを検討する。
