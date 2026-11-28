# 後頭部の毛束と外殻の比較

ベースは `codex/anime-vrm-quality` の `5c78518`（D3）。4頭身の正面・側面・背面を使用。背面画では中心付近の3束に、頭頂側から下へ開き、毛先で収束する境界が見える。描線から根元を推定し、束の中間点と毛先を別々に記録した。白いハイライトは束の上部を横断し、下端では濃い輪郭と奥にある色面が毛先の前後関係を示す。実際の頭皮上の根元と奥行きは不明。元のPNGは編集せず、注釈を別画像にした。

## 試作と採否

- **C 独立毛束**。断面の幅と厚みを先端で減らす閉じたリボンを3本生成。根元はD3の外殻に埋め、下端は裾を越える。同一UVに細い色帯と両縁の濃淡を追加し、MToonでレンダリング。背面の毛先は分かれたが、中腹に外殻との交差が疑われる断続した線が見え、3本だけの先端が中央に集中する。貼り付け方式は不採用。
- **S 外殻変形**。同じ毛先の位置を使い、外殻の裾を局所的に伸縮。閉じた外殻を維持し、形状変化は後面・下端に限定。裾の凹凸は出たが、毛束の前後関係が表れず、襟足が折れ曲がった一枚の面として見えるため不採用。
- **両試作の共通変更**。前髪は根元を少し埋め、先端に向け幅と厚みを減らした。横髪では既存の独立したピンクの塊を外し、側面メッシュの内向き法線に応じてUVをピンクへ混合した。側面のピンクの立体的な張り出しは抑えられたが、正面では原画のピンクの面積を十分に保てていない。頭頂の継ぎ目の改善も未達。
- **保持候補はD3**。全体として明確な造形品質の向上を確認できなかった。独立した試作VRMは次の方式の比較用に保存。三角形数はD3 45,966、C 45,922、S 43,822。差はインナーカラーの独立形状の置換とリボン追加による。軽量化の工程は保留。

同じthree-vrmの正面、45°、側面、135°、背面、頭頂、拡大、ワイヤー、背面Clay・Unlit・MToonを比較。CとSのglTF Validatorは各エラー・警告0。髪以外の69メッシュの属性とモーフ、Humanoidとノード名で照合した表情バインドはD3と一致。幾何交差の定量検査は未実施。

## 再現

`$addon` はVRM Add-on for Blender 4.10.5 ZIP。既存D3は [多視点試作の手順](multiview-hair.md) で再現する。ビルド後のビューアはlocalhostを利用できる環境で実行する。

```bash
fixtures=examples/fixtures/blonde-red-eyes
for variant in ribbon shell; do
  bash scripts/run_stylized_vrm.sh "$addon" "output/hair-ribbons-$variant" \
    --budget 30000 --lens-locks --uv-atlas --style mtoon --fit-front-face \
    --facial-flow-detail --refine-hair --rear-hair-pigment --stills \
    --views "$fixtures/views-4heads.json" --hair-guides "$fixtures/hair-ribbons-4heads.json" \
    --hair-variant "$variant"
  node scripts/paper_viewer/verify.mjs "output/hair-ribbons-$variant" --stylized --hair-study --stills
done
python scripts/rear_hair_review.py output/rear-hair-review "$fixtures/hair-ribbons-4heads.json" \
  output/hair-multiview-D3 output/hair-ribbons-ribbon output/hair-ribbons-shell
PYTHONPATH=scripts python -m unittest discover -s tests
```

## 切り替えと再開

Solで比較まで実施して停止。次は**Astra / High**を推奨。形状の原因は、覆いと毛束のメッシュが同じ場所を占めること、および後ろの輪郭を単一の裾で閉じるため毛束の前後関係が作れないこと。交差位置は未計測なので、幾何計測で確認する。Astraには外殻と毛束が同じ境界を共有する設計、または短い内側キャップと外側の薄い毛束で互いの担当面を分ける設計を比較してほしい。保存先は `output/rear-hair-review` と比較用ZIP。再開文面の例は以下。

> 4頭身モデルの後頭部造形を再開。references/rear-hair-handoff.md と D3・C・S の同一条件比較を読んでください。D3を維持し、まずCの交差位置を可視化してください。次に、外殻と毛束が境界を共有する案、または短い内側キャップと外側毛束が面を分担する案を後頭部中央3束で試作してください。ピンクの内側は正面の露出を維持してください。顔・身体・リグを固定し、背面・135°・側面・頭頂のClay／MToonで採否を決めてください。ポリゴン削減は後工程です。
