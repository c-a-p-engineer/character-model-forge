# プロシージャル造形・曲線の用語集

最初は **プロシージャルモデリング → 制御点とハンドル → 接線 → 断面スイープ → テーパー → スキニング** の順がおすすめ。作業手順は [曲線ベースの造形](curve-based-modeling.md) を参照。

**違い**：プロシージャルは「何を入力して、どの規則で形を作り直せるか」。ベジェは「通り道や輪郭をどの曲線で表すか」。手作業のベジェ編集もできるし、曲線を使わないプロシージャル造形もできる。

## プロシージャル造形・3Dメッシュ

| 用語 | 意味・使用例 | 解説 |
| --- | --- | --- |
| プロシージャルモデリング（Procedural modeling） | 手順や規則と入力から形を再生成する。ノード・Python・C++など実装方法は問わない。 | [Blender：ジオメトリノード入門（日本語）][nodes] |
| パラメータ（Parameter） | 太さ、房の本数、長さなど、形を調整する入力。乱数を使う工程では再現用に乱数シードも控える。 | [Blender：モディファイアーと入出力（日本語）][modifier] |
| ノード／ノードグラフ（Node / Node graph） | 処理単位を線でつなぎ、入力から出力までの流れを表す。 | [Blender：はじめに（日本語）][nodes] |
| プロファイル／断面（Profile / Cross-section） | 経路に沿って運ぶ円・楕円・板状の輪郭。毛束の厚みを決める。 | [Blender：Curve to Mesh（日本語）][mesh] |
| スイープ（Sweep） | 断面を経路に沿わせて面や立体を作る。押し出す方向が経路に沿って変わるイメージ。 | [Blender：Curve to Mesh（日本語）][mesh] |
| 押し出し（Extrude） | 点・辺・面を伸ばして、新しい辺や面を作る作業。 | [Blender：カーブ編集（日本語）][edit] |
| ベベル（Bevel） | メッシュでは角の面取り。Blenderのカーブでは断面を与えて厚みを作る機能名にもなる。「ベジェ」とは別。 | [Blender：カーブのジオメトリ（日本語）][geo] |
| テーパー（Taper） | 経路に沿って断面を細くすること。毛先・穂先など。 | [Blender：Taper Object（日本語）][geo] |
| トポロジー（Topology） | 頂点・辺・面のつながり方。輪郭が同じでも、つながり方が違えば動いたときの変形も変わる。 | [Khronos：glTFのMeshes（英語）][gmesh] |
| 法線（Normal） | 面や頂点が向く方向。陰影や面の見え方に影響する。 | [Khronos：glTFの頂点属性（英語）][gmesh] |
| UV（UV coordinates） | 3Dの表面に対して、2Dテクスチャのどこを使うかを指定する座標。 | [Khronos：glTFのテクスチャ座標（英語）][gmesh] |
| スキニング／ウェイト（Skinning / Weight） | 骨で頂点を動かす仕組みと、各骨の効き具合。曲線の形状とは別。 | [Khronos：glTFのSkins（英語）][gskin] |
| スプリングボーン（Spring bone） | 髪や飾りの二次動作を作る仕組み。カーブにしただけでは揺れない。 | [VRM：揺れもの（日本語）][spring] |

## ベジェ曲線・経路

| 用語 | 意味・使用例 | 解説 |
| --- | --- | --- |
| 制御点（Control point） | 曲線の形を決める点。三次ベジェの内側の2点は通常、曲線が通る点ではない。 | [MDN：SVGのパス（日本語）][svg] |
| アンカー／端点（Anchor / Endpoint） | 区間の始点・終点。隣の区間と共有して経路をつなぐ。 | [MDN：SVGのパス（日本語）][svg] |
| ハンドル（Handle） | 端点付近の向きと曲線の引かれ方を調整する。Blenderでは端点の左右にある。 | [Blender：カーブ編集（日本語）][edit] |
| 二次／三次ベジェ（Quadratic / Cubic Bézier） | 二次は端点2＋内側1、三次は端点2＋内側2。三次の方が両端の方向を別に調整しやすい。 | [MDN：SVGのパス（日本語）][svg] |
| スプライン（Spline） | 区間をつないで表す滑らかな曲線の考え方。ベジェ区間を複数つないだ曲線もその一例。NURBSとは同義ではない。 | [Blender：カーブの構造（日本語）][struct] |
| 接線（Tangent） | その位置で曲線が進む方向。三次ベジェは端点と隣の制御点を結ぶ向きで端の接線が決まる。 | [Michigan Tech：ベジェ曲線の微分（英語）][der] |
| 曲率（Curvature） | 曲線が局所的にどれだけ急に曲がるか。曲率半径が小さいほど急なカーブ。 | [Michigan Tech：ベジェ曲線の微分（英語）][der] |
| 連続性（C0 / G1 / C1） | C0は端点が同じ、G1は接線の方向も同じ、C1は同じパラメータ規約で接線ベクトルも同じ。折れを残す場合は無理に揃えない。 | [Michigan Tech：ベジェ曲線の微分（英語）][der] |
| ド・カステリョ法（de Casteljau's algorithm） | 制御点間を繰り返し線形補間して、曲線上の位置を求める。分割にも使える。 | [Michigan Tech：de Casteljau's Algorithm（英語）][cast] |
| サンプリング／再サンプリング（Sampling / Resampling） | 曲線を点列に変換する／取り直すこと。点を増やすと折れは目立ちにくいが、処理や頂点数も増える。 | [Blender：Resample Curve（日本語）][resample] |
| 弧長（Arc length） | 曲線に沿って測った距離。パラメータ t を等分しても、等距離になるとは限らない。 | [Blender：Resample Curve（日本語）][resample] |
| ロール／傾き（Roll / Tilt） | 経路の接線を軸に断面が回る角度。楕円やリボンは回転すると見え方が大きく変わる。 | [Blender：カーブのジオメトリ（日本語）][geo] |
| イージング用ベジェ（Easing Bézier） | 時間に対する進み方のカーブ。3D空間内の経路を形作るベジェとは用途が違う。 | [MDN：cubic-bezier()（日本語）][easing] |

[nodes]: https://docs.blender.org/manual/ja/4.4/modeling/geometry_nodes/introduction.html
[modifier]: https://docs.blender.org/manual/ja/4.5/modeling/modifiers/generate/geometry_nodes.html
[mesh]: https://docs.blender.org/manual/ja/4.4/modeling/geometry_nodes/curve/operations/curve_to_mesh.html
[edit]: https://docs.blender.org/manual/ja/4.5/modeling/curves/editing/curve.html
[geo]: https://docs.blender.org/manual/ja/4.5/modeling/curves/properties/geometry.html
[gmesh]: https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#meshes
[gskin]: https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#skins
[spring]: https://vrm.dev/vrm1/springbone/
[svg]: https://developer.mozilla.org/ja/docs/Web/SVG/Tutorials/SVG_from_scratch/Paths
[struct]: https://docs.blender.org/manual/ja/4.5/modeling/curves/structure.html
[der]: https://pages.mtu.edu/~shene/COURSES/cs3621/NOTES/spline/Bezier/bezier-der.html
[cast]: https://pages.mtu.edu/~shene/COURSES/cs3621/NOTES/spline/Bezier/de-casteljau.html
[resample]: https://docs.blender.org/manual/ja/4.5/modeling/geometry_nodes/curve/operations/resample_curve.html
[easing]: https://developer.mozilla.org/ja/docs/Web/CSS/easing-function/cubic-bezier
