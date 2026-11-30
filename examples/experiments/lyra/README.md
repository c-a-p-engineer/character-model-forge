# Lyra / 宵星リラ

金髪・赤い瞳のデフォルメ全身VRM。Vivi由来の顔・毛束・衣装・指・表情を使い、夜空を刺繍した紺のエプロンドレス、アイボリーのブラウス、編み上げブーツ、三日月と星の七宝風髪飾りにまとめた。今回の衣装は新しいデザイン。旧ベータViviを改変したモデルで、身体と衣装の基本造形は元の作者による。

## 再生成

[既存の4頭身Modular手順](../../../references/modular-avatar-m2.md)の保存済み出力（SHA-256 はスクリプトに固定）、[CC0の旧ベータVivi](../../../references/modular-avatar-m1.md)、Python 3.13、NumPy、Pillow、SciPyを使う。GPU・画像生成APIは不要。

リポジトリルートで次を実行。環境変数 BASE と VIVI はそれぞれ検証済みの modular-auto-4heads.vrm と Vivi.vrm のパスを指す。配布モデルと同じ埋め込みサムネイルを再現するときは配布物の thumbnail.png を指定する。省略すると同じアバターをサムネイルなしで生成できる。

```bash
mkdir -p output/lyra
/usr/bin/python3 examples/experiments/lyra/build.py "$BASE" "$VIVI" output/lyra/stylized-avatar.vrm --portrait thumbnail.png
echo '{"reference_only":true,"modular_review":true,"art_first_poses":true,"performance_review":true}' > output/lyra/stylized-export.json
npm ci --prefix scripts/paper_viewer
node scripts/paper_viewer/verify.mjs output/lyra --stylized --modular-study --stills
node scripts/validate_vrm_glb.mjs "$VALIDATOR_PACKAGE" output/lyra/stylized-avatar.vrm output/lyra/validator.json
```

## 実物の確認

- 全身26,298三角形。素体25,834に新規の髪飾り464を追加。髪・肌・衣装の頂点位置とモーフは元のチェックポイントを維持。生地の縫い目に沿って色分けし、裾の紺の生地に星座を加えた。足首をまたぐブーツの上下を別々のUVに合わせて着色した。
- 初作では明るい金色の月が金髪に同化した。紺のエナメル面を加え、顔の横の小さなシルエットを読めるようにした。髪飾りは頭部に追従する。垂れた石に独立した物理は設定していない。
- VRM 1.0。54 Humanoidボーン、13種のモーフ付きプリセット。既存の驚きモーフを標準プリセットに接続。5母音を個別に動かして5種類の異なる顔のレンダーを確認した。
- 旧Viviの髪ジョイント名を照合し、19本のチェーンをSpring Bone 1.0へ設定。頭の衝突球を1個配置。three-vrm 3.6.0で読み込み、45ステップ・60Hzの首振りで28の計算対象ジョイントを取得。最大局所回転は約0.162 rad。揺れは頭部動作のテストで確認。激しいダンスや全アプリ互換は未検証。
- 検証器はKhronos glTF Validator 2.0.0-dev.3.10。最終VRMはエラー0・警告0。three-vrmで正面・斜め・左右側面・背面、笑顔、片目閉じ、驚き、発音、挙手・脚のポーズを撮影した。VRChat、VSeeFace、Warudo、Unityへの直接インポートはこの試験の対象外。
- 新しいVRMの利用条件は埋め込みのVRM 1.0メタデータを参照。利用者はEveryone、法人を含む商用利用と改変再配布を許可し、クレジットを求める設定。表記例は「宵星リラ / Character Model Forge、素体 Vivi / pixiv Inc.・VRoid Project」。個別の用途制限は埋め込みメタデータに記載。元のViviは[公式の個別CC0モデル](https://vroid.pixiv.help/hc/ja/articles/900000088126)。
