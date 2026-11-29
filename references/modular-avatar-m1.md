# Modular Avatar Generation — Milestone 1

## 判定

既存資産で顔と毛束の造形品質を改善できることを、実際の全身VRMで確認した。原画に合わせた全身としては70点相当を確認できていない。人間による比較評価のためここで停止し、後続マイルストーンには進まない。

| 候補 | 形状・外観 | 三角形 | VRMバイト | 生成時間 |
| --- | --- | ---: | ---: | ---: |
| A/D3 | 現行をバイト単位で維持。原画のTシャツ・短パン・靴・アホ毛を再現。背面は丸い外殻面が目立つ。 | 45,966 | 1,985,092 | 再利用 |
| B | Viviのボブ、素体、衣服とリグを保持。体を詰めて頭を拡大。髪を金色、瞳を赤へ。目の開口と毛の層が立体的。ワンピース、ブーツ、前髪の形、細身の体が原画と異なる。 | 25,834 | 15,163,972 | 16.36 s |
| C | Bの顔・身体・衣服にDarkness Shibuの短いアシメボブを交換。短い毛先、耳周りの立体感、横方向のシルエットは読みやすい。生え際に段と下地の露出があり、ヘアピン、アシンメトリー、ワンピース、ブーツが残る。 | 33,758 | 15,175,856 | 21.89 s |

B/Cの身体は各11,008三角形、顔は各3,150、髪本体はB 11,676、C 19,600。頭皮パーツは身体メッシュに含まれる。写真比較の同じ照明下で、Bの後頭部には毛流れに沿って色と面が連続し、Cの先端は薄い面が段を作る。D3はイラストとの一致、Bは形と資産間の整合性、Cはパーツ交換の実証に使う。キャラクター定義は手作業。首から頭頂までの設計枠は全高34%で、首を除いた厳密な4頭身計測は未実施。元の全身服を維持した。適合するCC0のTシャツ・短パン・クロッグの組み合わせは確認できず、交換や既存服のサイズ調整は未実施。最初に差し替えたHairSample_Femaleは猫耳と長い横束が原画から離れるため、採用候補から外した。高度なフィッティングD、ハイブリッドEは未着手。

100点の暫定所感。順序は原画 / 顔 / 髪 / 質感 / 身体・服 / 多視点 / 変形 / ポリゴン。Aはユーザー提示の58点を据え置き。Bは 8 / 16 / 12 / 8 / 4 / 7 / 6 / 4 = **65**、Cは 9 / 16 / 10 / 8 / 4 / 7 / 6 / 3 = **63**。これは静止画と短いポーズ列に基づく主観評価。交差の全ポーズ走査、広い視線・表情域の評価、商用品質判定は未実施。開発工数は記録しておらず、生成時間はBlenderの実測。

## 実装と技術検証

JSONで素材のID・ハッシュと寸法・色を指定する。ベースのメッシュ、ボーンのレスト位置、表情の絶対座標に同じ区分的な変形を適用して、UV・ウェイト・表情を維持する。髪の交換は頭ボーンの位置と顔幅の比で整列し、互換範囲をガードする。Cの髪は頭ボーンに再バインド。移植した髪の二次揺れと、VRM 0.xのSpring Bone移行は未実装。MToonテクスチャは元のαと濃淡を使って着色した。鼻側面の一部に濃い点が見える。メッシュの重なり、元テクスチャ、レスト変形のどれが原因かは未特定。

Blender 4.3.2とVRM Add-on 4.10.5でVRM 1.0をCPU出力。A/B/Cともthree-vrmでロードし、360°での正面復帰、手足を曲げたポーズ、瞬き、母音「あ」の表示変化を確認。動画は48枚を12 fpsで撮影し、1620×750、30 fps、4秒のH.264に変換。デコードも確認済み。回帰テスト23件成功。glTF ValidatorはA/B/Cともエラー0。警告はA 0、B 32、C 30。旧VRM由来のUnlitと他の材質拡張の同居と、ノーマルマップのタンジェント自動生成に関するもの。ビューア間の見え方の差は未検証。ウェイト総和誤差はB/Cとも最大約1.35e-7。B/CのVRM 1.0はHumanoid 54項目と活性モーフ付きの表情12種を含む。

## 外部資料と採用範囲

- CharacterStudio `293182bf4a6087f4a4a7fd00e4fbdfb590029da7`（MIT）。`CharacterManifestData.js` の部品・カテゴリ管理、`manifestRestrictions.js` と `characterManager.js` の競合判定、`VRMExporter.js` のVRM書き出しを確認。カテゴリと互換性検査を素材定義から分ける考え方を採用。React/Three.jsのUIやアセット、NFT関連処理は利用していない。 [CharacterStudio](https://github.com/M3-org/CharacterStudio/tree/293182bf4a6087f4a4a7fd00e4fbdfb590029da7)
- Vivi、Darkness Shibu、および不採用のHairSample_Femaleはpixivの旧ベータCC0系。Viviは公式の個別CC0表記を確認。Darkness Shibuは配布元のAvatarSample_D_Darkness／β Ver AvatarSample_1の来歴と内蔵タイトル・CC0を照合。HairSample_Femaleは公式一覧に明記。取得元は `madjin/vrm-samples@e16eb187100149a315ad92c3c9968f1d5baa6c7d`。使用する2ファイルのSHA-256は実験JSONに記録。 [Vivi公式](https://vroid.pixiv.help/hc/ja/articles/900000088126) · [公式CC0一覧](https://vroid.pixiv.help/hc/en-us/articles/4402614652569) · [配布の来歴](https://opengameart.org/content/vroid-studio-cc0-models)
- HairMesh `3b8e9fe634a7994dfbf68b31c348672401531625`（GPL-3.0）。ガイド間を面で接続し、厚みや接続部を管理するBlender編集方式。既存の毛髪資産を優先する今回の自動ビルドでは実行・移植していない。 [HairMesh](https://github.com/riel-gab/hairmesh/tree/3b8e9fe634a7994dfbf68b31c348672401531625)
- lochara、Hamr、AniForgeは既存の調査結果を再利用。既存素体を保持し、選んだ素材だけを交換する設計にはlocharaが近い。Blender Add-on for VRMの入出力とMToonを使用。新たな衣装ライブラリや第三者デモ資産は取り込んでいない。 [既存調査](external-research.md) · [VRM Add-on](https://vrm-addon-for-blender.info/) · [アニメ髪の造形資料](https://blenderartists.org/t/flat-modeling-anime-toon-hair/1204349)

## 再現

`$addon_dir` は検証済みVRM Add-on 4.10.5 ZIPを展開した親ディレクトリ。 `$sources` は上記ミラーの `vroid/beta`。Aは [D3の再現手順](multiview-hair.md) を参照。

```bash
mkdir -p output/modular-A
cp output/hair-multiview-D3/stylized-avatar.vrm output/modular-A/
printf '%s\n' '{"reference_only":true,"modular_review":true}' > output/modular-A/stylized-export.json
for c in B C; do
  blender -b -t 4 --factory-startup --offline-mode --python-exit-code 1 \
    --python scripts/modular_avatar.py -- "$addon_dir" "$sources" \
    examples/experiments/modular-four-head.json "output/modular-$c" --candidate "$c"
done
for c in A B C; do
  node scripts/paper_viewer/verify.mjs "output/modular-$c" --stylized --modular-study
done
python scripts/modular_avatar_review.py output/modular-review examples/fixtures/blonde-red-eyes \
  output/modular-A output/modular-B output/modular-C
PYTHONPATH=scripts python -m unittest discover -s tests
```
