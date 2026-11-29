# 原画保持型の全身2D試作

## 入力と到達範囲

2026-11-29のCloud作業。開始時は `codex/anime-vrm-quality`、Keshin2Dの前回コミット `f65fa62`。今回の添付正面PNGの実ファイルは取得できなかった。添付ディレクトリにあったZIPは側面と背面の2枚のみ。ライブラリ、両リポジトリと作業領域も調べた。前回の腰上生成PNGは別素材として比較資料だけに使用した。

試作入力は所有者提供のリポジトリ検証用画像 `examples/fixtures/blonde-red-eyes/blonde-red-eyes-4heads.png`。添付の絵とは別の、開いた目と白い縁取りのあるショートパンツのイラスト。画像全体の再生成をしていない。SHA-256は `14903b391a9f7783414e672d6db78141a2ebb8333f2116c6d50b3f2a340616ae`、1024×1536、RGBA。アルファ0は1,082,384画素、1–254は490,480画素、255は0。アルファ1–7の16,284画素に遠方のゴミがある。境界は `[0,14,956,1536)` からアルファ8以上で `[187,16,836,1523)` に変わる。可視素材にはすべて保存し、リグ入力に限りアルファ1–7を除去した。

## 実行・視覚検証

| 項目 | 結果 |
| --- | --- |
| 見えている原画画素 | 有効アルファの490,480画素すべてでRGBAを保持。可視レイヤー再合成はアルファも一致。差分画像は全黒。 |
| 実際のリグの静止状態 | 同解像度に縮小して比較するとアルファ127閾値のIoU 0.9955、重複領域RGBの平均絶対差4.42/255。メッシュ化・テクスチャ補間を含む最終表示の値。 |
| パーツと隠蔽 | 頭部、前髪、左右の横髪、アホ毛、首、目と瞳、口、Tシャツ、袖、短パン、左右の腕・手・脚・足元を分離。目と口の裏、および袖下の狭い肩接続部に限定して補完。耳、奥側の後ろ髪、靴内部や手指は独立素材化していない。 |
| リグと入出力 | image2live2d 0.2.0で30パーツ、4,569頂点、7,334三角形、11本の物理チャンネル、4,775,350バイトのINP。上流の構造QAを通過し、コンテナと30画像を読み戻した。PSDtoPNG再合成で0画素変更、同じPSDを上流CLIからINPへエクスポートした。 |
| 実レンダリング | Cloud Chromium/SwiftShaderで静止画と30秒・30fps・900枚の映像を生成。音声AACと映像H.264を最後までデコード。ずんだもんの既存WAVと音素JSONを再利用、音量によらない5母音。 |
| 処理時間 | 4頭身のリグ生成26.75秒。静止画・動画の描画とエンコード・デコード確認42.71秒。 |
| 視覚確認 | 中立、まばたき、笑顔、驚き、5母音、手振り、両腕の前腕上げ、重心移動、軽い屈伸と足踏み。横と上下は正面近傍の小さな変形。奥行きレイヤーや完全な横顔は未制作。 |
| 可動上の課題 | 肩より高い大きな腕上げ、独立した手首・足首・指のポーズ、指差し、接地付き歩行、IKは未達。片腕を伸ばすジェスチャーを収録した。強い腕操作では袖のつなぎ目が角張り、屈伸時に足元が滑る。目の下絵と口の陰影に補完の痕跡が見える。 |
| 再現性 | Pythonの固定60Hz・シード8294で物理を再生。WebGLで中立フレームのハッシュ一致。6頭身の別イラストでも同じコードからINPと表示を確認。衣装や髪型が大きく異なるデータは未検証。 |

### 反復結果と方式の差

最初は胴体のフォールバックマスクが描画順の低い脚を上書きし、上流リグにひざ制御が生成されなかった。所有権の優先順位を描画順と切り離すと、胴体の手前と奥にある部品を保持できた。袖境界と髪を別パーツ化すると、体と頭の輪郭を保ったまま動かせる範囲が増えた。肩角度は左右同符号が外向きで、両肘にも前腕の上げを加えると両腕の動きが読み取りやすくなった。

上流の標準INPルートは、顔のX/Yでグループに対称な縮みを入れる。今回のブラウザ描画では同じIRRに保存された頭部格子の符号付きキーを双線形補間して使うため、左右・上下で異なる描画になる。大きな変形を避けるため係数0.42へ制限した。この追加は静止画と動画に用いたビューアの挙動で、外部nijiliveビューアの表示確認は未実施。上流のキーフォームによる頂点変形で動作するため、通常の線形ブレンドスキニングの骨ウェイトは生成しない。可視化は、元ガイドの関節、実際の三角格子、ひじ・ひざ操作に対する頂点の最大変位をそれぞれ示す。

比較シートには前回Keshin2Dの腰上素材と、同じ検証画像を使ったPaper VRMの既存正面レンダーも掲載した。それぞれ既存画像の参照で、統一レンダラーの比較や今回のパーツからのKeshin2D再生成は行っていない。新しい目の開閉と頭の向きは新ビューアで確認した。

## OSS選定とライセンス

| 候補 | 実施・採否 |
| --- | --- |
| [See-through](https://github.com/shitagaki-lab/see-through/tree/fc4440db7c076518e313f378e28b1504e9886a95) | コードはApache-2.0。アニメ特化、LayerDiff 3Dで透過パーツと隠蔽を生成し、Marigoldで前後を決めPSDに出力。1280で標準12–16GB VRAM、NF4で約8GBという上流記載。CPU offloadや低解像度でも公式経路はCUDAを使う。GPUデバイスがないCloudでは推論未実行。利用可能な公式CPU/ONNX経路は確認できず、重み取得や移植は見送った。 |
| [image2live2d](https://github.com/Wzhang3912/image2live2d/tree/714e7cc9191f1ef6c9a1732c80e8b566ec127d6b) | Apache-2.0。既分割PNGとPSDの両方から、CPUで意味パーツのメッシュ化、階層、変形、物理とINP出力を実行。公式同梱サンプルで30パーツ・40パラメータを生成した。独自に描き直す経路やCubism SDKは使わなかった。 |
| [rig-c/parts](https://github.com/rig-c/parts/tree/41edb7875559b1df5f8e2cefd066fb744dcc39e2) | MIT。See-through出力の整理と変換を調査。上流重みと外部ホストは別条件で、今回は追加コンポーネントの導入を見送った。 |
| [Qwen-Image-Layered](https://github.com/QwenLM/Qwen-Image-Layered/tree/54c4fe47e76d745775e03fc66ee38457280ed9ea) | コードと[公開モデル](https://huggingface.co/Qwen/Qwen-Image-Layered)はApache-2.0。重なりを補完してPSD化できるが、サンプル経路はCUDA・bf16。アニメ全身の部位命名や画素一致は別工程。推論は未実行。 |
| [SAM 2](https://github.com/facebookresearch/sam2/tree/2b90b9f5ceec907a1c18123530e92e794ad901a4) | コードとチェックポイントはApache-2.0。指示された可視領域のマスク候補として有用。隠蔽補完、アニメ固有の意味分類、パーツ順やリグは別工程。GPU向け公式例を確認、今回は推論なし。 |
| [Keshin2D](https://github.com/rotejin/Keshin2D/tree/028bd9a61c1f65f2b73f2a41460ba01eb9221dee) | 本体MIT。既存の腰上プレビューと話者制御を保持。全身形式の転写と再レンダーは今後の比較。 |

See-throughの重みは、作者のApache-2.0付与に加え、元モデル由来のOpen RAIL系条件が残る。モデルカードは条件付き商用利用を記載。再配布やホスティングには用途制限の反映が必要になる。今回、重みは同梱していない。[LayerDiff 3D](https://huggingface.co/layerdifforg/seethroughv0.0.2_layerdiff3d) · [Marigold](https://huggingface.co/layerdifforg/seethroughv0.0.1_marigold)

検証用画像の利用条件は[fixtureの来歴](../examples/fixtures/blonde-red-eyes/README.md)参照。生成アバターや画像素材への追加ライセンス付与は行っていない。音声はローカルVOICEVOX Core 0.17.1の既存クリップ（style 3）を動画内で表示した。[VOICEVOXの利用規約](https://voicevox.hiroshiba.jp/term/) · [音源利用条件](https://www.zunko.jp/con_ongen_kiyaku.html)

## 再生成

Headless Chromium 156、Python 3.12.14、FFmpeg 7.1.5。Browser用ChromiumはOSパッケージで入れ、FFmpeg、ffprobe、Noto Sans CJKも利用する。試作で使用した直接依存は `scripts/fullbody_2d/requirements.txt` に固定した。image2live2dのCPUパスは `PYTHONPATH` から読み込む。GPUランタイム、学習済みモデル、APIキーは不要。

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r scripts/fullbody_2d/requirements.txt
git clone https://github.com/Wzhang3912/image2live2d.git /tmp/image2live2d
git -C /tmp/image2live2d checkout --detach 714e7cc9191f1ef6c9a1732c80e8b566ec127d6b
export PYTHONPATH="scripts:/tmp/image2live2d/src"
FIX=examples/fixtures/blonde-red-eyes
RUN=output/fullbody-replay
mkdir -p "$RUN"
python scripts/fullbody_2d/assets.py "$FIX/blonde-red-eyes-4heads.png" "$RUN/assets" \
  --guide "$FIX/rig-4heads.json" --semantic examples/experiments/fullbody-2d/four-head-layers.json \
  --terms "Owner-supplied repository fixture for testing" --write-psd
python scripts/fullbody_2d/rigging.py "$RUN/assets" "$RUN/puppet"
python scripts/fullbody_2d/rendering.py "$RUN/puppet" "$RUN/assets/source.png" "$RUN/render" \
  --wav /path/to/zundamon.wav --timing /path/to/zundamon-timing.json
python scripts/fullbody_2d/evaluation.py "$RUN/assets" "$RUN/puppet" "$RUN/render" "$RUN/review"
PYTHONPATH=scripts python -m unittest discover -s tests -v
```

`--wav` と `--timing` を省略すると無音デモ。ブラウザは既定で `/usr/bin/chromium` を使う。成果物の `puppet` ディレクトリを配信するとビューアを使用できる。例は `python -m http.server --bind 127.0.0.1 --directory "$RUN/puppet" 8000`、URLは `http://127.0.0.1:8000/viewer.html`。スライダーで任意の姿勢を確認できる。フレーム単位では `window.forgeFrame(index, frames, options)` が透過PNGのbase64を返す。`frames` は `render/timeline.json`の配列、`options` は `width`、`height`、`position: [x,y]`、`scale`。同一フレームはブラウザの直前状態に依存しない。Remotionの実運用は未検証。

### 外部で分割したPSDの取り込み

GPU環境でSee-throughのコードとモデル条件を確認し、権限のある画像のみ実行する。上流CLIは `python inference/scripts/inference_psd.py --srcp INPUT.png --save_to_psd`。外部GPUでの実行自体は今回未検証。作成済みPSDは原画と**同じキャンバス**に位置合わせし、ピクセルレイヤー名から意味役割へのJSONを添付する。背景や使用しないレイヤーは値 `null` を指定する。`assets.py SOURCE OUT --psd file.psd --mapping names.json --terms "..." ` が可視画素を元PNGから再取得し、PSDの内容を別パーツに隠れた箇所にだけ使う。未割り当ての画素があれば停止するので、原画とPSDの差や低アルファの除外方針を確認する。`visible.mapping.json` に実例がある。

## 次の工程

1. 添付正面PNGをファイルとして登録し、透過境界を診断。See-throughのPSDか位置ガイドを用意し、この試作品と同じ再合成ゲートで原画の一致を確認する。
2. 腕上げで見える袖・脇と、髪で隠れる額・耳を補完。上腕から手首まで連続したウェイトを持つ方式を比較し、ひざを曲げたときの足接地も測る。
3. 同じパーツのKeshin2D頭部エクスポート、髪型と衣装の違う3例目、Remotionでのバックグラウンド透過合成、独立したINPランタイムの確認を追加する。
