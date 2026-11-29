# 4頭身の原画寄せ

4頭身の三面図を基準に、D3の顔、髪の形、体型、Tシャツ・短パン・クロッグを利用した。Viviによる自動選定版は服、靴、前髪が別デザインになるため、この比較ではD3を基準にした。原画の赤い瞳、ピンクのインナー、アホ毛を維持した。新しい外部アセットは使用していない。

- 正面の布領域からTシャツの胴回りを3箇所で補正。元の肩と衿を維持し、幅は元の約97〜98%で、折り目の位置も同じ断面に追従。
- 側面・背面イラストの布色と陰影を、法線とα・布マスクで支持された箇所だけ既存UVへ転写した。背景や肌が入りやすい輪郭ぎわでは転写量を下げた。
- シャツの明色は固定した暖色照明で赤みが残ったため、ベースUVと同じテクスチャを弱い発光として使い、原画の冷たい白に寄せた。輪郭線は顔の外側、髪、服、靴へ部位別に設定。短パンの白い縁は外側へ少し出し、靴を暗い青灰色へ調整した。
- 髪の形状はD3のまま。正面の配色を淡く調整した。襟足の細かな毛先、靴の細部、横顔の描線は原画との差が残る。

## 検証

同じカメラ、照明、骨格姿勢でD3と比較した。側面は原画と同じ右向き。画像の前景を高さ400に揃えた比較で、白い布領域のRGB平均絶対誤差（0〜255）は正面26.13→18.98、側面21.41→17.73、背面34.50→24.00。白布領域は原画の色・αで抽出してモデル前景との重なりを比較した。全身シルエットIoUは正面 .863→.864、側面 .810→.811、背面 .835→.837。この値は画面上の一致であり、隠れた形状の精度は表さない。三角形数は45,966、VRMは2,053,572バイト。

D3と同じスキン・Humanoid・表情定義を保持。髪以外のメッシュのうち、位置等に変更があるのは胴部、折り目4メッシュ、短パンの裾2メッシュ。顔および体のメッシュとモーフのペイロードは同じ。three-vrmで頭・肩・肘・膝・手首・指・アホ毛の変形と復帰、瞬き、5母音を検証。glTF Validatorはエラー・警告ともに0件。回帰テスト28件。使用ビューア以外での見え方は未検証。

## CPUでの再生成

Blender 4.3.2、VRM Add-on 4.10.5。ライブラリや素材の追加取得は不要。ヘッドレスビューアはローカルのHTTPサーバーを利用する。

```bash
views=examples/fixtures/blonde-red-eyes/views-4heads.json
mkdir -p output/fourhead-reference-d3
cp output/hair-multiview-D3/{stylized-avatar.vrm,stylized-export.json} output/fourhead-reference-d3/
bash scripts/run_stylized_vrm.sh "$addon" output/fourhead-reference-v2 \
  --budget 30000 --lens-locks --uv-atlas --style mtoon --fit-front-face \
  --facial-flow-detail --refine-hair --rear-hair-pigment --reference-finish \
  --views "$views" --stills
for ver in d3 v2; do
  node scripts/paper_viewer/verify.mjs "output/fourhead-reference-$ver" --stylized --modular-study
done
python scripts/fourhead_reference_review.py output/fourhead-reference-delivery-v2 "$views" \
  output/fourhead-reference-d3 output/fourhead-reference-v2 --video
```
