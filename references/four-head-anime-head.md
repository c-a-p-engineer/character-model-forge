# 4頭身の頭部造形と表情

原画寄せ版（`74b72dd`）の衣装、体型、配色、赤い瞳を基準に、髪と顔を同条件で比較した。正面、45°、横顔、斜め後ろ、背面をthree-vrmの同じポーズとライトで撮影した。

- 鼻の独立メッシュを外し、鼻筋・鼻先・頬・あごの浅い起伏を一枚の顔面に統合した。目、眉、頬、口の位置と表情モーフは同じ面の奥行きを参照するため、斜めと横から見た時の位置関係を保つ。
- 前髪・横髪の断面を薄くし、根元を少し埋め、先端に向けて幅と厚みを減らした。中央の前髪は先端をわずかに下げた。後頭部は端で面を内側へ返し、毛流れと同じ位相で裾の先端と谷を作る。ひと続きの面を変形したので、新しい束を既存の外殻に重ねていない。
- 初回試作は、襟足を短くしたことで内側のピンクが背面から三角に見えた。内側の毛束を奥へ納め、先端を細くした2回目を保存。前から見えるピンクは残した。原画のように後頭部の毛束が一束ずつ重なる構造はまだ再現できていない。

頭部の形が少し変わったため、全身シルエットIoUは正面0.864→0.862、側面0.811→0.808、背面0.837→0.834。原画とのピクセル一致を上げる変更ではなく、輪郭と髪の重なりの見え方を整えた。顔を除く髪以外の52メッシュの属性・インデックス、スキン・Humanoidは原画寄せ版と同一。三角形は45,966→48,014。増加分の主因は顔の中央に追加した鼻筋周りのサンプル。VRMは2,117,820バイト。新しい外部素材は使用していない。

three-vrmで頭・肩・肘・膝・手首・指・アホ毛、瞬きと5母音を確認し、瞬きと「あ」の同時適用も45°から撮影。比較動画は同一の回転・ポーズ列、1080×750／30fps。glTF Validatorはエラー・警告0。Python回帰テスト31件。

## 再生成

Blender 4.3.2、VRM Add-on 4.10.5。比較元は [原画寄せ版](four-head-reference-fit.md) を参照。

```bash
views=examples/fixtures/blonde-red-eyes/views-4heads.json
bash scripts/run_stylized_vrm.sh "$addon" output/fourhead-anime-v2 \
  --budget 30000 --lens-locks --uv-atlas --style mtoon --fit-front-face \
  --facial-flow-detail --refine-hair --rear-hair-pigment --reference-finish \
  --anime-head --views "$views" --stills
for build in fourhead-reference-v2 fourhead-anime-v2; do
  node scripts/paper_viewer/verify.mjs "output/$build" --stylized --modular-study
done
python scripts/fourhead_reference_review.py output/fourhead-anime-delivery "$views" \
  output/fourhead-reference-v2 output/fourhead-anime-v2 --head --labels "Reference fit" "Anime head" --video
PYTHONPATH=scripts python -m unittest discover -s tests
```
