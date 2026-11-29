# 学習済み3D生成のCPU検証

## 判定

- **N1、生成メッシュを直接利用**。TripoSRは4頭身の正面原画1枚から、CPUだけで頂点色つきの全身GLBを出力できた。原画の頭身、ボブのおおまかな外周、手足の姿勢を捉えた。一方で目・口、前髪の端、アホ毛、袖や短パンの縁、手指が丸い起伏になり、原画の特徴を保てない。後ろ髪に筋状・粒状の起伏が生じる。直接VRMにする案は見送る。
- **N2、厚みと外形の参照**。左右・高さ・正面を揃え、生成に使っていない側面・背面の原画と輪郭を比較した。粗い全体寸法や視点ごとの厚みを検討する用途に限り保留する。髪の毛先や顔はフィッティングの拘束に使わない。既存素体への変形は未実施で、側背面の実資料がある場合はそれを優先する。
- **N3、既存素体とニューラル出力の組み合わせ**。既存Forgeの顔・髪・衣装のメッシュは別々に扱え、表情・ウェイト・UVも持つ。TripoSRは主要部が1つにつながっており、パーツ交換に使える境界が得られなかった。現行パーツの置換は保留。明確な部位の分離が得られるモデルを利用条件つきで試せる場合に再評価する。

SDユニティちゃん、SDトーコちゃん、Viviの技法は前回の実物解析を品質基準として継続使用。TripoSRの生メッシュは、アニメ調の顔や艶のある薄い毛束という評価点で近づいていない。100点基準は維持し、動作・表情の項目は未評価とした。 [従来の構造比較](anime-mesh-architecture.md) · [材質比較と参考資産の利用条件](npr-benchmark.md)

## TripoSRを選んだ理由とCPU向けの変更

TripoSRは入力画像から学習済みの画像エンコーダと交差注意で三平面特徴を推定し、密度等値面から頂点と三角形を作る。解析・輸出にはネットワークを使わない。公式コードは `107cefdc244c39106fa830359024f6a2f1c78871`、MIT。重みはHugging Faceの `5b521936b01fbe1890f6f9baed0254ab6351c04a`、MIT、匿名公開。tokenizerの構成JSONに使用したDINO-ViT-B/16は `f205d5d8e640a89a2b8ef0369670dfc37cc07fc2`、Apache-2.0。DINOの別重みは不要で、TripoSRの出力用チェックポイントに含まれる。 [公式コード](https://github.com/VAST-AI-Research/TripoSR/tree/107cefdc244c39106fa830359024f6a2f1c78871) · [モデルカード](https://huggingface.co/stabilityai/TripoSR/tree/5b521936b01fbe1890f6f9baed0254ab6351c04a) · [論文](https://arxiv.org/abs/2403.02151) · [DINO設定](https://huggingface.co/facebook/dino-vitb16/tree/f205d5d8e640a89a2b8ef0369670dfc37cc07fc2)

公式のCLIには `--device`、`--chunk-size`、`--mc-resolution`、`--no-remove-bg`、`--model-save-format` がある。元CLIは背景除去を無効にしてもベイク用のxatlas等を先にimportする。今回は必要なモジュールだけを呼び出し、元画像のアルファで境界を取り、灰色の正方形に合成した512 pxの入力を別保存した。透明域の微弱な画素で人物が小さくならないよう、領域の検出にはアルファ128を使用する。

`scripts/triposr_cpu.patch` はDINOの設定をローカルファイルに限定し、背景除去を必要時だけimportする。等値面抽出はCUDA/C++拡張の代わりにscikit-imageのCPU版Marching Cubesを使用。形状推論と色の推定は公式の学習済みネットワークを使用する。重み、TripoSR設定、DINO設定のSHA-256を実行前に照合。PyTorchの `weights_only=True` と `mmap=True` を指定し、GLBには座標変換、法線、頂点色を含めた。メッシュのUV展開、ベイク、リグ、MToon書き出しは別工程。

### 実行時に解消した問題

1. ワークスペースの空き容量は開始時約2.3 GiB。CPU用PyTorchを入れると1,677,246,742バイトの公式重みを同じファイルシステムに置けず、初回取得が中断した。原画・既存の成果物を保持し、重みを専用の共有メモリ領域に取得してハッシュを照合した。
2. モデルをmetaデバイスで初期化する試みはPyTorch/TransformersのViT初期化で失敗。CPU初期化に切り替え、公式ローダーと同じ `OmegaConf.resolve` をモデルの構築前に実行した。
3. 初回出力のGLBは明示法線がなく、面の境界が大きく見えた。96³を再生成し、法線込みGLBで比較した。下地の凹凸と輪郭の崩れは残り、次に128³でも確認した。

## 実測と静止画の読み方

Cloudのcgroup上限はCPU 2コア相当、RAM 8 GiB。GPUデバイスは検出されなかった。Python 3.12.14、PyTorch 2.7.1+cpu、Blender 4.3.2、2スレッド、チャンク8,192で実測した。

| 候補 | 頂点 | 三角形 | 出力バイト数 | 重みロード〜出力 | PythonのピークRSS |
| --- | ---: | ---: | ---: | ---: | ---: |
| TripoSR 96³、法線あり | 3,856 | 7,708 | 201,752 | 33.17秒 | 2,358.0 MiB |
| TripoSR 128³、法線あり | 6,862 | 13,720 | 358,068 | 34.88秒 | 2,359.1 MiB |
| Forge G（既存VRM 1.0） | — | 45,634 | 2,369,492 | 9.66秒（前回のPNG前処理〜出力） | — |

TripoSRの計測はダウンロード、ハッシュ照合、入力合成、Blender描画を含まない。メモリはプロセスRSSで、重み保存先のメモリ利用を別途足した測定値ではない。両GLBは水密、面の向きが一貫。96³は7,700＋8、128³は13,704＋16三角形の2連結成分。glTF Validator 2.0.0-dev.3.10のエラー・警告はどちらも0、bufferView.targetのヒントは4件。頂点共有と水密性は、変形向けのエッジループを保証しない。

Geometry Angles / Head AnglesはBlender Workbenchで、全高比と角度を揃えた正・斜め・側・背の比較。Forge GはバインドのTポーズ、TripoSRは原画に近いAポーズ。Design and ColorではTripoSRの照明なし頂点色と、既存three-vrmのForge MToonを並べた。この列は異なる表面設定の見え方を確認する用途。TripoSRにはMToon、テクスチャアトラス、リグ、表情を設定していない。96³から128³に上げると輪郭の段差は一部緩和したが、顔の目鼻と髪の境界、後頭部の凹凸は残った。96³を簡便な再現候補とし、128³は解像度の比較用に保存する。

生成時に参照していない側面・背面原画と、全高と横中心を合わせた輪郭比較では、頭側36%のIoUが96³で側面0.746・背面0.807、128³で0.748・0.799、Forge Gで0.850・0.897。36%の帯には肩の一部も入り、視点やポーズの差も含む。側面原画は向きを反転し、色付きの重ね図では原画のみを緑、3Dのみを橙、重なりを紫で表示。全身の正面で96³が高い値を出した理由にはポーズの一致が含まれる。形状フィッティングでTripoSRが改善を生むという実証は得られていない。

## CXP Character Forgeから持ち帰った工程

`db9f7a2318a350a0c8542790fe3af7e338f72b93` の `SKILL.md`、制作・表情・テクスチャ・リグのreferencesと、`tripo_proxy.py`、`bootstrap.py`、`component_tex/proj_bake.py`、`component_tex/tb_restore.py` などを読んだ。CXPのチェックアウトに明示の全体ライセンスは見つからず、通知によるとbootstrapが取得する上流 `SucRunBug/tripo-3d` にもライセンス宣言が確認されていない。外部スクリプトの実行、インストール、複製は行わず、手順をForgeの検証に反映した。代理コードには画像のmultipartアップロードとジョブのPOSTがあり、今回のローカル推論とは別系統。 [CXPの調査時点のソース](https://github.com/CXP-2024/cxp-character-forge/tree/db9f7a2318a350a0c8542790fe3af7e338f72b93) · [第三者通知](https://github.com/CXP-2024/cxp-character-forge/blob/db9f7a2318a350a0c8542790fe3af7e338f72b93/THIRD_PARTY_NOTICES.md)

- 最初に全身を用意し、正・側・背のClayで、頭・前髪・後ろ髪・手・衣服の境界と隠れる部分を点検する。髪や顔が分離できない場合は、色やバインドで押し切る前に別のメッシュを残す。
- 部位交換では顔と首の接続、毛束の根元、袖口を横からも判定。投影を使うなら、面のグループID・座標変換を保存し、深度遮蔽と面の向きで採用視点を選ぶ。分割やUVを変更する前に元モデルを保持する。
- アニメーションへ進む候補だけに、骨格・ウェイト・代表変形・表情の順で確認を追加する。形が独立に生成された二つの頭部は、連続した表情モーフとして扱わない。

## 残りの公開技術

以下はコード、モデルカード、手順または論文の調査。ローカルでの生成試験は未実施。HF集計の容量はリポジトリ全体の値で、1回の最小推論のダウンロード量ではない。

| 技術 | 得られる情報 | 判断と条件 |
| --- | --- | --- |
| StdGEN | Aポーズ正規化、部位別の多視点画像、意味領域付きの再構築、髪などの領域ごとの精緻化 | コードApache-2.0、重みカードもApache-2.0表記だが、配布元READMEの重みは研究目的という記述を尊重し、商用利用へ持ち込まない。CUDA 11.8・Torch 2.1・xFormersの公式手順が前提。HFの総量は約21.9 GB。GPU環境で権利確認を済ませた研究用の次候補。 [コード](https://github.com/hyz317/StdGEN/tree/f1b0c822689dc2539c774bb73090a67c66e2e766) · [重み](https://huggingface.co/hyz317/StdGEN/tree/8d12f6e3e279a2aac9bb957236c1e8e3c13549c0) |
| CharacterGen | ポーズを正規化し、多視点生成と三平面再構築を別工程にできる | コードとモデルカードはApache-2.0。Python 3.9の二段推論とGPU依存があり、HFの総量は約24.0 GB。CPU移植は保留。多視点間の姿勢統一は、原画とモデルの比較にも使える。 [コード](https://github.com/zjp-shadow/CharacterGen/tree/f329a835dbd5003060a5653eafd83d4d8868b043) · [重み](https://huggingface.co/zjpshadow/CharacterGen/tree/5b733f0e90d9fe51a126c8462ea33d49ae3bdabe) |
| Nexus | 粗→密のオクツリー頂点生成と、Spacetime Intervalによる面の接続推定を分離する拡散法 | 論文ページと公開リポジトリ検索で実装・重みを確認できず、移植は保留。頂点数とは別にエッジフロー、パーツ境界、編集性を検証する方針に活用。 [論文](https://arxiv.org/abs/2607.13563) |
| HoloPart | 分割済みメッシュの見えない領域を補完する。公式例はパートIDを事前に持つGLBを入力 | コード・カードMIT。公式CUDA環境で、入力の分割が別途必要。N1の連結面から直接パーツが得られるとは判断しない。 [コード](https://github.com/VAST-AI-Research/HoloPart/tree/48dd632c9a7412e6688573bb4f153e0ade7e7325) · [重み](https://huggingface.co/VAST-AI/HoloPart/tree/29cdb1417121842c4c4d59b9d283cc734f8c3aec) |
| UniRig | 既存のメッシュに骨格とスキニングを予測 | コード・カードMIT。公式案内の生成要件はCUDA GPUとVRAM 8 GB以上。今回はForgeのHumanoidを維持し、髪の分割と形状が改善した段階で検討。 [コード](https://github.com/VAST-AI-Research/UniRig/tree/6793c6640ff01c8fb389f3993434124bb43d2933) · [重み](https://huggingface.co/VAST-AI/UniRig/tree/36842e2b5947e9e60f89275b83208c8e74071c63) |

無料GPUランタイムの割当、VRAMとディスクは確認していない。許諾を確認した公開テスト画を使う場合、StdGENは公式の `infer_canonicalize.py` → `infer_multiview.py --low_vram` → `infer_slrm.py` → `infer_refine.py`、CharacterGenは公式のPython 3.9環境で2D/3D Stageを順に実施する。クラウドGPUへユーザーの原画を送る場合は事前に利用者の承認が必要。

## 再現手順

Linux x86-64、Python 3.12、CPU版PyTorch。依存は `scripts/requirements-triposr-cpu.txt`。以下はリポジトリのルートで実行する。ダウンロード後の推論はオフラインで実行できる。空きディスクを確保するか、ローカルのメモリ領域を重み保存先に使う。

```bash
work=/tmp/forge-neural-replay
mkdir -p "$work/weights"
python3.12 -m venv "$work/venv"
py="$work/venv/bin/python"
"$py" -m pip install --no-cache-dir 'torch==2.7.1+cpu' --index-url https://download.pytorch.org/whl/cpu
"$py" -m pip install --no-cache-dir -r scripts/requirements-triposr-cpu.txt

git init "$work/TripoSR"
git -C "$work/TripoSR" fetch --depth 1 https://github.com/VAST-AI-Research/TripoSR.git 107cefdc244c39106fa830359024f6a2f1c78871
git -C "$work/TripoSR" checkout --detach FETCH_HEAD
git -C "$work/TripoSR" apply "$PWD/scripts/triposr_cpu.patch"

src=https://huggingface.co/stabilityai/TripoSR/resolve/5b521936b01fbe1890f6f9baed0254ab6351c04a
for name in model.ckpt config.yaml; do
  curl -fL "$src/$name" -o "$work/weights/$name"
done
curl -fL https://huggingface.co/facebook/dino-vitb16/resolve/f205d5d8e640a89a2b8ef0369670dfc37cc07fc2/config.json \
  -o "$work/weights/dino-config.json"

fixture=examples/fixtures/blonde-red-eyes
art="$fixture/blonde-red-eyes-4heads.png"
ref=output/anime-mesh-review/G
review=output/neural-replay
LIBGL_ALWAYS_SOFTWARE=1 blender -b --offline-mode --python-exit-code 1 -t 2 \
  -P scripts/neural_mesh_preview.py -- "$ref/stylized-avatar.vrm" "$review/ForgeG" --addon "$addon_dir"
for size in 96 128; do
  folder="$review/N1-$size"
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 \
    "$py" scripts/run_triposr_cpu.py "$work/TripoSR" "$work/weights" "$art" "$folder" --resolution "$size"
  LIBGL_ALWAYS_SOFTWARE=1 blender -b --offline-mode --python-exit-code 1 -t 2 \
    -P scripts/neural_mesh_preview.py -- "$folder/mesh.glb" "$folder"
  "$py" scripts/neural_mesh_review.py "$folder" "$review/ForgeG" "$art" "$review/compare-$size" \
    --forge-npr "$ref" --references "$fixture/views-4heads.json"
done
PYTHONPATH=scripts python -m unittest discover -s tests
```

`addon_dir` は展開済みVRM Add-on 4.10.5の親ディレクトリ。GとMToon静止画は [候補Gの再現手順](anime-mesh-architecture.md) に従って用意する。Neuralメッシュだけの描画ではアドオンは不要。
