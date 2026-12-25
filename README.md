# 無重力ドローンの練習コース集

無重力の空間で、決められた**位置**と**向き**を通ってゴールする。そのための自作コース300個です。

![コース12個を斜め上から見た図。四角が始まり、オレンジがゴール](docs/gallery.svg)

*黒い四角が始まり、緑の丸が通る地点、オレンジの丸がゴール、丸から出た線が目標の正面の向き*

**[ブラウザでコースを3Dで見る](https://kibo-flight-viewer.pages.dev)** ／ **[みんなの記録を見る](https://kibo-flight-viewer.pages.dev/ranking)**

> [!NOTE]
> 個人が作った非公式のものです。どの大会の公式コースでもなく、公式の座標やデータは入っていません。本番のコースを予想したものでもありません。飛ばし方の見本は付けていません。

## 使い方

ダウンロードして、`courses/` のJSONを読み込みます。どの言語からでも使えます。

```bash
git clone https://github.com/hamadareo/space-drone-courses.git
```

Gitがない場合は、このページの緑色の **Code** → **Download ZIP** で保存できます。

```python
import json

courses = json.load(open('courses/levels.json', encoding='utf-8'))
for point in courses[0]['points']:
    print(point['id'], point['position'], point['attitude'])
```

## コースの種類

| ファイル | 内容 | 数 |
|---|---|---:|
| [`levels.json`](courses/levels.json) | 段階1（やさしい）〜10（難しい）。上がるほど地点が増え、広がり、大きく回り、乱れも強くなる | 50 |
| [`special.json`](courses/special.json) | 難所10種 | 50 |
| [`terrains.json`](courses/terrains.json) | 地形30種。丘、渦巻き、8の字、二重らせん、曲がった廊下、離れ小島など | 150 |
| [`lengths.json`](courses/lengths.json) | 1回の移動の長さをそろえたもの（0.3、0.8、1.3、1.8、2.4 m） | 25 |
| [`extreme.json`](courses/extreme.json) | **最難関**5種。段階10より地点が多いか範囲が狭く、乱れはすべて最大 | 25 |

### 最難関

| 名前 | 地点 | レベル3の範囲 | 難しいところ |
|---|---:|---|---|
| 大迷宮 | 20 | 8 cm・8度 | 立体の格子を回る |
| 針の穴 | 12 | **3.5 cm・3.5度** | 範囲がとても狭い |
| 宙返り | 16 | 7 cm・7度 | 毎回、ほぼ反対を向く |
| 往復地獄 | 12 | 7 cm・7度 | 約2.8 m離れた両端に地点が分かれる |
| 全部入り | 18 | 5 cm・5度 | 多い、狭い、目印が近い |

<details>
<summary>難所10種の一覧</summary>

| 名前 | 難しいところ |
|---|---|
| その場で回る | ほとんど動かず、向きだけを大きく変える |
| 逆さまの連続 | 毎回、反対を向く |
| 端から端 | 地点が両端に分かれている |
| 密集 | 地点が近くに集まっている |
| 遠いゴール | ゴールだけが始まりから4.5 m離れている |
| 狭い許容範囲 | 合格の範囲がふつうの6割 |
| 斜めだけ | いつも機体の斜めの方向に進む |
| 目印が近い | 目印までが12〜25 cm |
| 長い一直線 | 地点が6 mの直線に並ぶ |
| 12地点で広い | 地点が多く、離れている |

</details>

## コースの形式

```json
{
  "name": "段階1-0",
  "start": [0.0, 0.0, 0.0],
  "rough": 0.0,
  "points": [
    {"id": 1, "position": [-0.0555, -0.1314, 0.2694], "attitude": [-0.042744, 0.176951, 0.57911, 0.794665], "marker": [0.1148, 0.4469, 0.0581]}
  ],
  "goal": 6,
  "position_limits_m": [0.1, 0.2, 0.3],
  "angle_limits_deg": [10.0, 20.0, 30.0]
}
```

（`points` は、はじめの1つだけを載せています）

| 項目 | 意味 |
|---|---|
| `start` | 始まりの位置（m）。向きは `[0, 0, 0, 1]` |
| `points[].position` | 通る位置（m） |
| `points[].attitude` | 目標の向き。クォータニオン `[x, y, z, w]` |
| `points[].marker` | 目印の位置（m）。目標の向きのとき、機体の正面にくる |
| `goal` | ゴールの `id`。最後に通る |
| `position_limits_m`、`angle_limits_deg` | レベル3、2、1の範囲 |
| `rough` | おすすめの乱れの大きさ（0〜1） |

## コースを増やす

Python 3.6以上だけで動きます。

```bash
python3 make_courses.py 100 my_courses
```

60種類を100個ずつ、計6,000個を `my_courses` に作ります。同じ番号からは同じコースができます。

## 挑戦して記録を載せる

最難関25コースと、段階1〜10の0番は、記録を **[みんなの記録](https://kibo-flight-viewer.pages.dev/ranking)** に載せられます。Python 3.6以上だけで動きます。

1. [`my_control.py`](my_control.py) の `mine` に、自分の飛ばし方を書く。初めは空で、機体は動きません
2. 飛ばして試す。何も送りません
   ```bash
   python3 challenge.py 段階1-0
   ```
3. ゴールできたら、記録を送る
   ```bash
   python3 challenge.py 段階1-0 --send 名前
   ```

各地点のレベルと通過時間が、自動でサイトに載ります。コース名の一覧は `python3 challenge.py` で出ます。

**ルール**
- 始まりから、すべての地点を通ってゴールします。順番は自由で、ゴールは最後です。制限時間は300秒です。
- 判定を頼んでから**1秒間**の、いちばん悪いずれでレベルが決まります。位置と向きのうち悪い方です。
- 範囲の外なら通過できず、頼み直しです。
- 順位は、各地点のレベルの合計が高い順、同じなら速い順です。同じ名前では、いちばん良い記録だけが残ります。

**機体**（説明用に決めた数で、実在の機体のものではありません）

| 重さ | 慣性モーメント | 力の上限 | トルクの上限 | 計算の間隔 |
|---:|---:|---:|---:|---:|
| 3 kg | 0.02 kg m² | 0.1 N | 0.01 Nm | 0.04秒 |

壁や空気の抵抗はありません。`rough` に応じて、外乱と、受け取る位置や向きのばらつきが加わります。

**送られるもの**
- 名前、コース名、力とトルクの記録だけです。プログラムの中身は送りません。
- 名前は公開されるので、本名は使わないでください。
- レベルと時間は、サイトが記録から飛ばし直して計算します。

## 連絡先

コースの案、間違いの報告、載せた記録を消したいときは、[Issues](https://github.com/hamadareo/space-drone-courses/issues) へどうぞ。

## ライセンス

[MIT](LICENSE)。自由に使い、変え、配れます。

---

**English:** 300 original practice courses (JSON) for a free-flying robot in zero gravity. Write your own controller in `my_control.py`, fly with `python3 challenge.py 段階1-0`, and add `--send NAME` to post your result. No sample controller and no competition data are included. Unofficial.
