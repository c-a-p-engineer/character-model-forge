# Modular Avatar Generation — 画像からのパーツ選択

## 動作確認

Milestone 1の素材とVRMエクスポータを再利用した。透過画像の縦方向にシルエット幅を取り、広い頭部の直後の持続するくびれを検出する。半透明の縁はα200で除外。頭部上部から髪色を採取し、左右の目の候補領域に共通して現れる彩度と色相を探す。まつ毛の暗色を避けるため、共通色相の明るめの色を使う。パーツの順位は正面の髪のシルエット非対称度、カタログの形状目安、交換時のコストで決める。素材の利用条件と互換性は順位付けの前に確認する。

カタログには検証済みの素体Viviと、純正のViviボブ、交換候補のDarkness Shibuボブを登録した。候補側の非対称度は選定用の暫定的な目安。外部メッシュを新規に取り込んでいない。側面・背面は正面と頭部比率が整合するかを記録する。形状を決める値は正面から取得し、追加図を使った3Dフィッティングは今後の工程。推定できない瞳色は未設定のまま素体の色を保持する。衣服、靴、インナーカラー、アホ毛は未解決のスロットとして出力する。

| 入力 | 頭部の画像高さ比 | 抽出した髪色 / 瞳色（sRGB） | 選択 | 出力時間 |
| --- | ---: | --- | --- | ---: |
| 4頭身の正面・側面・背面 | 正面35.9%、側面35.2%、背面35.4% | `#fde1ab` / `#b2403c` | Viviボブ | 16.17秒 |
| 6頭身の正面1枚 | 21.9% | `#fbd99f` / `#c8413a` | Viviボブ | 16.25秒 |

比率は画像上の頭頂から首のくびれまでであり、あごまでを測る頭身とは定義が異なる。両方で対称に近い髪が観測され、交換の実物比較で継ぎ目が出た非対称ボブは下位になった。6頭身では首の位置が上がり、頭の大きさも相対的に小さくなった。服・靴はViviのものが残る。髪色は原画から取得したが、レンダーではMToonと素体の陰影の影響で金茶寄りに見える。同一キャラクターの2種の頭身での比較で、別の絵柄、背景つきの画像、横顔が正面入力の場合の汎用性は未検証。背景つきの不透明画像は明示的に拒否する。メッシュは両方25,834三角形。Spring BoneのVRM 0.xからの移行は前段同様に未実施。

VRM 1.0の2ファイルをBlender 4.3.2、VRM Add-on 4.10.5でCPUビルド。three-vrmで両方の手足ポーズ、瞬きと母音「あ」、360°後の正面復帰を検証。比較動画は4頭身だけ撮影した。glTF Validatorは両方エラー0・警告16。MToonを持つ材質から競合する旧Unlitフラグを外したため、手動版の32件から減少した。残る16件はノーマルマップのタンジェント自動生成。回帰テスト26件通過。選択器のテストは、ライセンス情報欠落と互換性違いを除外する経路、交換候補を選ぶ経路、目の色を推定できない場合を含む。交換経路のVRMについてはMilestone 1で実物確認済み。

## 素材の利用条件

- 出力に使った旧ベータ版Viviは、pixivが個別にCC0と明記し、VRM内のメタデータもCC0。配布ファイルとカタログのSHA-256をビルド時に照合する。Darkness Shibuは前段で確認したCC0の候補で、今回の出力に含まれない。 [Vivi公式の条件](https://vroid.pixiv.help/hc/ja/articles/900000088126) · [候補と配布元の調査](modular-avatar-m1.md#外部資料と採用範囲)
- ミラーの `vroid/beta/clothes/tshirt_tpose.glb` は形状候補として確認した。GLBにはライセンスや元モデルのIDがなく、ミラーのCC0記載は特定のモデルを対象としている。このGLBがその対象から取り出されたと確認できる根拠がないため、カタログや成果物への収録を見送った。pixivは一般のプリセットをCC0とはしていない。特別条項のないデータの商用利用を認めているが、出典不明のミラーのGLBについて個別条件を確定できない。 [対象ファイル](https://github.com/madjin/vrm-samples/blob/e16eb187100149a315ad92c3c9968f1d5baa6c7d/vroid/beta/clothes/tshirt_tpose.glb) · [VRoid Studioガイドライン](https://vroid.com/en/studio/guidelines)
- QuaterniusのUniversal Base Charactersは公式にCC0の表示を確認した。今回のTシャツ・短パン・クロッグの候補として対応する一式とVivi骨格との互換性は確認できず、採用していない。VRoidプリセットの適用候補は、原配布元、該当する条件、骨格および上半身・下半身の被覆を確認してから追加する。 [Quaternius公式](https://quaternius.com/packs/universalbasecharacters.html)

## 再現

`$addon_dir` と `$sources` は [Milestone 1](modular-avatar-m1.md#再現) と同じ。

```bash
fixture=examples/fixtures/blonde-red-eyes
catalog=examples/experiments/modular-catalog.json
python scripts/modular_select.py "$fixture/blonde-red-eyes-4heads.png" "$catalog" \
  output/modular-select-4/selection.json --side "$fixture/blonde-red-eyes-4heads-side.png" \
  --rear "$fixture/blonde-red-eyes-4heads-back.png"
python scripts/modular_select.py "$fixture/blonde-red-eyes-6heads.png" "$catalog" \
  output/modular-select-6/selection.json
for n in 4 6; do
  out="output/modular-select-$n"
  blender -b -t 3 --factory-startup --offline-mode --python-exit-code 1 \
    --python scripts/modular_avatar.py -- "$addon_dir" "$sources" "$out/selection.json" "$out"
done
node scripts/paper_viewer/verify.mjs output/modular-select-4 --stylized --modular-study
node scripts/paper_viewer/verify.mjs output/modular-select-6 --stylized --modular-study --stills
PYTHONPATH=scripts python -m unittest discover -s tests
```

次は、権利を確認できた衣服の形状とViviの腕・腰・足のアンカーを照合した上で、Tシャツなど1カテゴリずつ既存衣服から置換する。顔と髪では背景以外の色が混じる例を別の絵柄で検証し、パーツカタログの形状目安を実際のレンダーから計測できるようにする。
