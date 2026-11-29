# TripoSRの部位抽出と既存VRMへのフィッティング

## 比較の結論

N1は前回の全身GLB 96³・128³を使用。N2では髪・Tシャツ・靴を個別に生成した。マスクで周囲の顔・腕・足を除く効果を確認したが、3部位とも裏側の立体構造を再構築できず、相互に接続できる部品には採用しなかった。N3では頭部の形状を壊さず、既存Forge Gの後頭部外殻だけを側面原画に寄せる試作VRMを出力した。ニューラル髪の推定奥行きは原画と大きく食い違い、フィッティングには採用しなかった。N4のニューラル部品差し替えは保留した。

既存の顔、頭身、Tシャツ、短パン、靴の構造を維持し、Unityちゃん系の基準に対する完成度は未達とする。今回の試作VRMは素材選定の比較用であり、Gを標準候補として維持する。 [前回の全身生成](neural-3d-generation.md) · [SDユニティちゃん、SDトーコちゃんとの面構成比較](anime-mesh-architecture.md) · [Viviと既存素体フィット](external-head-study.md)

## 入力と方法

正面・側面・背面を前回の `views-4heads.json` から読む。画像中で確認できる頭、髪、前髪、後ろ髪、顔、身体の露出部、Tシャツ、短パン、片側の靴、アホ毛を手描きポリゴンで指定。不可視の顔や後ろ髪の面を別方向の原画から捏造せず、部位が見える方向だけ登録した。奥の足は選ばない。輪郭付近には少量の元画素の混入や切り落としがある。シャツ側面では手に隠れた部分を透明のまま保持。入力は切り抜きだけで、不可視領域の補完は未検証。

実装はマスクの合成と共有の矩形切り出しを行い、画面上の座標、縮尺、アンカー、画像のハッシュを `parts.json` に保存する。手描き座標はフィクスチャJSONに分離しており、エンジンで固有画像を参照しない。矩形とマスクを同じキャンバスサイズで入力し、`--keep-frame` で推論側の再トリミングも無効化。マスク以外のフレーミングは揃えた。これにより、正面crop 96³と正面mask 96³の差をマスク、同じ正面maskの96³と128³の差を抽出格子として扱える。同じ画像の2解像度では画像エンコードを再利用する。

比較画像の正面は入力カメラへの方向。側面・背面を入力した追加比較の表示角度は、その入力方向を0°とする。Blender WorkbenchのClay、ワイヤー、光を当てない頂点色を使い、既存パーツと形状を比較した。試作VRMは同じthree-vrmシーンでGとMToon・Clay・Unlitを比較し、Gの座標原点と縮尺を試作にも固定した。SD参考モデルとViviは前回のレンダーを技法の基準として再利用する。異なるアバター間の姿勢、素材、形状の差はそろえていない。

## 造形上の結果

- 髪はアホ毛と外周を認識する。正面マスクで透明にした顔の領域が背面まで抜け、全体が薄い輪になる。後ろ髪のみの背面資料でも薄い面が生成され、ボブの周囲を包む奥行きは得られなかった。矩形だと顔の起伏が髪と同じ連結成分に残る。
- Tシャツは袖、襟、裾の正面輪郭が明瞭になった。側面は薄く、袖筒と襟の開口が衣服として成立しない。原画の線や影が浅い凹凸に変換され、128³で衣服構造の改善は確認できなかった。
- 靴は正面からストラップの端と穴の位置を拾うが、穴はくぼみ止まり。靴の開口、足との接続、つま先の奥行きを評価するには側面を追加で確認した。各方向を独立推論したため、そのまま重ねても同じ靴の一貫した形状にはならない。
- 前回のN1と今回のN2の全身・部位数値は別の正規化条件を含む。メッシュを単純に並べても尺度、姿勢、隠れ領域は揃わない。N1の頭上部、胴、足底付近を高さ帯で計測した値を記録した。首・肘・膝などの関節位置は画像・メッシュから推定できる精度を確認しておらず、既存リグの関節を使う。

## 実測

CPU 2コア相当・メモリ上限8 GiB。11モデル全てをBlenderで読み込み、4方向で描画した。glTF Validator 2.0.0-dev.3.10は11 GLBと試作VRM全てエラー・警告0。GLBは全て1連結成分で水密。穴を実際に開けた服や靴が得られたことは意味しない。

| 部位 | 矩形 96³ 三角形 | マスク 96³ → 128³ 三角形 | マスク 96³ → 128³ 奥行き／高さ | 側面原画による参考比 |
| --- | ---: | ---: | ---: | ---: |
| 髪 | 12,300 | 8,268 → 15,092 | 0.177 → 0.164 | 0.843 |
| シャツ | 13,952 | 11,048 → 19,804 | 0.107 → 0.105 | 0.576 |
| 靴 | 18,620 | 12,528 → 22,940 | 0.225 → 0.219 | 1.463 |

参考比は側面マスク幅／正面マスク高さを、各ビューの全高で補正して算出。衣装の隠れやポーズ差があるため厳密な3D計測値ではない。矩形96³の奥行き／高さは髪0.270、シャツ0.179、靴0.562。矩形は奥行きが増えることもあるが、背景ではなく実物の顔・腕・足が含まれるため、形状をそのまま採用できない。後ろ髪の背面マスクも奥行き／高さ0.158。側面の靴はつま先・靴底・ストラップが読みやすくなるが、正面からは細く、ストラップの分離や貫通穴は得られなかった。

正面マスク各モデルの重み読み込み〜GLB出力は28.5〜30.6秒、最大RSSは約2.29 GiB。同じキャンバスのエンコードは解像度間で共有する。対照と追加ビューは同時に行った描画等を含むCPU競合下の実測で32.0〜71.6秒。計測外は元絵加工、ハッシュ検証、レンダー。個別の時間・頂点・ファイル容量・連結数は `metrics.json` に保存した。

## N3の変形と保全

側面原画の登録軸と髪マスクの後端から、世界座標の後端を推定する。ニューラル髪の深さ／高さを原画の髪の高さで換算し、既存前面に接続した場合の後端を候補にする。画像座標とモデル座標の変換は直交方向・一様スケールを仮定した近似。原画と推定の差が全高の2%以内の場合だけ25%混合する。今回は差が約324 mmで閾値31.5 mmを超えた。原画だけを使う対照と、ニューラル推定を提示した試作は同じ出力になった。

Forge Gにある `Flowed hair cap` の後端を約11.6 mm後方へ伸ばした。前側の位置を固定し、奥行き方向の滑らかな減衰で変形する。法線は変形の逆転置を使って再正規化する。4,633頂点の位置・法線と位置の最小最大以外のGLBデータはバイト単位で同一。45,634三角形、インデックス、UV、ウェイト、Humanoid・Spring Bone・表情割り当て、既存MToonを維持。輪郭差は小さく、髪型の魅力や毛束構造が改善したという判定は得ていない。Viviは許諾済みCC0の比較元として扱い、新規の素体変更や資産転用は今回見送った。

同一three-vrmで首・肩・肘・膝・手・アホ毛の代表変形、瞬きと5母音を静止画とプログラムで確認。静止画に現れない深い貫通、UVの伸びの定量検査、長時間の髪揺れは未検証。明示的なベイク、正面／多視点投影、UV転写の新規比較も未実施。ここでは形状破綻が色で隠れるのを避け、頂点色と既存UV・MToonを別々に確認した。次の投影実験では同じ形状・UVでベースカラーと描線を比べ、遮蔽と面の向きで視点を選び、影の二重焼きを検査する。

## 外部技術の再確認

TripoSRのコード・重みはMIT。前回のハッシュ照合済みローカル環境を再利用した。CXP Character Forgeは制作順、部位分け、遮蔽を見ながらUVに書き戻す考え方を参照し、明示ライセンスを確認できないコードの転用は行っていない。StdGENは意味領域つき出力の比較候補だが、公式READMEの重みは研究目的とする記述に従う。CharacterGenは姿勢を揃えた多視点生成向け、HoloPartは分割済みメッシュの隠れた形状を補完するための候補。3方式ともCUDA向けの公開手順であり、この試験では実行していない。 [既存のコミット固定と個別利用条件](neural-3d-generation.md#残りの公開技術)

- PartCrafterは1枚から整合した複数部位を共同生成する。公式コード・公開モデルカードはMIT、公式手順はCUDA。画像を外部へ送信せず実行できる環境を確保した場合に再評価する。 [実装と環境](https://github.com/wgsxm/PartCrafter) · [モデルカード](https://huggingface.co/wgsxm/PartCrafter)
- PartPackerも部位単位を出力する。公式説明でFP16推論は約10 GBのGPUメモリ。公開重みはNVIDIA Non-Commercial Licenseであり、今回の商用候補からは外した。 [公式実装](https://github.com/NVlabs/PartPacker) · [重みの利用条件](https://huggingface.co/nvidia/PartPacker)
- Hunyuan3D-Partは全体メッシュの分割から部位を作る。独自Community Licenseの対象。今回は導入していない。GarVerseLODは衣服テンプレートを変形して開口を残す形状設計の参考。実装に含まれるSMPL-Xなどの条件と学習済み重みの来歴は採用前に個別確認が必要。今回は設計調査のみ。 [Hunyuan3D-Partと条件](https://github.com/Tencent-Hunyuan/Hunyuan3D-Part) · [GarVerseLOD](https://garverselod.github.io/)

## 再現手順

前回の資料に従い、TripoSR 107cefd、PyTorch 2.7.1+cpu、重み・DINO設定、Blender 4.3.2とVRM Add-on 4.10.5を準備。Forge Gは前回の静止画とVRM、ポーズ検証用のエクスポート情報を使用。 `work`、`addon_dir` はそれぞれTripoSR環境と展開済みアドオンの実パス。作業はリポジトリのルート。 [環境構築](neural-3d-generation.md#再現手順) · [Forge G](anime-mesh-architecture.md)

```bash
fixture=examples/fixtures/blonde-red-eyes
root=output/neural-parts
base=output/anime-mesh-review/G
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 LIBGL_ALWAYS_SOFTWARE=1
python scripts/neural_part_inputs.py "$fixture/views-4heads.json" "$fixture/part-masks-4heads.json" "$root/inputs"

infer() {
  "$work/venv/bin/python" scripts/run_triposr_cpu.py "$work/TripoSR" "$work/weights" \
    "$root/inputs/$1/$2/$3.png" "$root/runs/$1-$2-$3" --keep-frame --resolution "${@:4}"
}
for part in hair shirt shoe; do
  infer front "$part" mask 96 128
  infer front "$part" crop 96
done
infer rear hair mask 96
infer side shoe mask 96
find "$root/runs" -name mesh.glb -print0 | while IFS= read -r -d '' model; do
  blender -b --offline-mode --python-exit-code 1 -t 2 -P scripts/neural_mesh_preview.py \
    -- "$model" "${model%/*}/view" --part --size 320
done

python scripts/neural_hair_fit.py "$base/stylized-avatar.vrm" "$root/inputs/parts.json" \
  "$root/runs/front-hair-mask/96/inference.json" "$root/fit/stylized-avatar.vrm" \
  --shell 'Flowed hair cap' --hair-token hair bangs cowlick strand lock
mkdir -p "$root/matched-G"
cp "$base/stylized-avatar.vrm" "$base/stylized-export.json" "$root/matched-G/"
node scripts/paper_viewer/verify.mjs "$root/matched-G" --stylized --stills
node --input-type=commonjs - "$root" <<'JS'
const fs = require("node:fs");
const root = process.argv[2];
const {referenceAlignment} = JSON.parse(fs.readFileSync(root + "/matched-G/stylized-viewer.json"));
const manifest = JSON.parse(fs.readFileSync(root + "/matched-G/stylized-export.json"));
manifest.reference_alignment = referenceAlignment;
fs.writeFileSync(root + "/fit/stylized-export.json", JSON.stringify(manifest));
JS
node scripts/paper_viewer/verify.mjs "$root/fit" --stylized --stills
mkdir -p "$root/fit-poses"
cp "$root/fit/stylized-avatar.vrm" "$root/fit-poses/"
cp output/anime-architecture-G/stylized-export.json "$root/fit-poses/"
node scripts/paper_viewer/verify.mjs "$root/fit-poses" --stylized --stills
python scripts/neural_part_review.py "$root" "$root/matched-G/stylized-avatar.vrm" \
  output/neural-study/N1-smooth-96/mesh.glb output/neural-parts-review
PYTHONPATH=scripts python -m unittest discover -s tests
```

`neural_mesh_preview.py` の `--mesh-pattern` で既存VRMの部位比較を同じClay設定で描画できる。対象は髪 `hair|bang|cowlick|strand|lock|flyaway`、シャツ `T-shirt|Sleeve|Collar band|fabric fold|Hem crease`、靴 `(Shoe (upper|sole)|Heel strap( hinge)?|Vent) right`。それぞれ出力先を `$root/forge-part-hair`、`$root/forge-part-shirt`、`$root/forge-part-shoe` にすると比較に加わる。 `--addon "$addon_dir" --part --size 320` を渡す。
