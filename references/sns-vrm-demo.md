# SNS向けVRM動作デモ

使用モデルは `570ed71` の [4頭身アニメ調版](four-head-anime-head.md)。VRMファイルをコピーしてthree-vrmで直接読み込んだ。SHA-256 は `e20a401647487c90419688be6cc0ff0066a1123bafbd95e455a93a32d73aefbf`。モデルと表情データは編集していない。

27秒。原画からVRMへ切り替え、手振り・まばたき・口パク・首の左右と傾き、腕を広げる動き・肘・足踏み・膝・腰の傾き、360°回転、締めの手振りを順に配置した。左右を見る動きは首で表現した。最新モデルに独立した笑顔のモーフはないため、締めは母音 `ee` の口形を軽く適用した。字幕に未搭載機能の宣伝は含めていない。足元はポーズ毎にスキニング後の最下点を床に合わせた。固定足の厳密なIKや衣服との物理衝突判定は行っていない。

VOICEVOX Core 0.17.1、通常のずんだもん（style 3）をローカルCPUで3クリップ合成した。母音の開始・終了時刻を0–1の補間ウェイトにし、同じクリップ開始時刻を映像と音声に使用。無声化は閉口。動画フッターと投稿文に `VOICEVOX:ずんだもん` を表示した。 [音源利用条件](https://www.zunko.jp/con_ongen_kiyaku.html) · [ローカル音声セットアップ](motion-suite.md)

## 再生成

Blenderでの再エクスポートは不要。three-vrm 3.6.0、three.js 0.180.0、ヘッドレスChromium、Python/Pillow、FFmpeg、Noto Sans CJKを使用する。ローカルの一時HTTPサーバーでVRMを描画する。CPU描画解像度は432×576で、字幕は1080×1920で合成。映像は30fpsでサンプリングした。

```bash
work=output/sns-regenerate
avatar=output/fourhead-anime-v2
mkdir -p "$work/voice"
"$voicevox_python" scripts/voicevox_sample.py \
  "$voicevox_onnx_library" "$open_jtalk_dictionary" "$voicevox_model" "$work/voice/intro" \
  --text 'イラストから、スリーディーキャラクターへ。キャラクターモデルフォージを開発中なのだ！'
"$voicevox_python" scripts/voicevox_sample.py \
  "$voicevox_onnx_library" "$open_jtalk_dictionary" "$voicevox_model" "$work/voice/body" \
  --text 'まばたきや口パク、手振りに足踏み。イラストのキャラクターが、こうして動くのだ！'
"$voicevox_python" scripts/voicevox_sample.py \
  "$voicevox_onnx_library" "$open_jtalk_dictionary" "$voicevox_model" "$work/voice/turn" \
  --text '横や後ろも見てね。もっとアニメらしいキャラクターを目指すのだ！'
python scripts/sns_demo.py prepare "$avatar/stylized-avatar.vrm" "$work" \
  --manifest "$avatar/stylized-export.json" \
  --art examples/fixtures/blonde-red-eyes/blonde-red-eyes-4heads.png --voice "$work/voice"
node scripts/paper_viewer/verify.mjs "$work" --sns
python scripts/sns_demo.py encode "$work"
```

別のVRMでは `prepare MODEL.vrm OUT` に差し替えられる。既存Forgeの参照ジョイントは任意。同じ頭身を仮定せず、スキニング後の全高でカメラに収める。原画がない場合はVRMの導入、`--voice` を省くと字幕付き無音デモになる。音声付きでは5母音のモーフが必要。質感・衣服との干渉・出力前の権利は新しい素材ごとに確認する。

## 検証

FFprobeのストリーム情報、尺、フレーム数を `sns-report.json` に保存する。全フレームの見切れを背景との差分で検査し、H.264とAACを最後までデコードする。3クリップの母音タイミングに基づく5種類の口形アクティブを確認した。代表フレームは手振り、腕を広げる動き、足踏み、正面・背面を確認した。Xへの投稿は行わず、投稿文案のみ生成した。
