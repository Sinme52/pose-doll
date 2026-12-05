# ポーズの形式とプリセット

## 目次

- [自然な姿勢の目安](#自然な姿勢の目安)
- [ポーズJSON](#ポーズ-json)
- [便利な使い方](#便利な使い方)

## 自然な姿勢の目安

**上半身を直立にしない。** 人はほとんどの姿勢で、胴体を少し前に傾け、肘を軽く曲げている。新しいポーズを書くときも、次の値を目安にする。
- 胴体の前傾（`spine.bend` と `chest.bend` に分けて入れる）：立ち 2〜4°、歩き 約11°、走り 15〜20°、構え 10〜15°
- 前傾したぶんだけ、`head.nod` を少しマイナスにして視線を前に戻す。
- 肘は 15〜30°、走りでは約90° 曲げる。
- 立ち姿は片足重心にするとよい。`root.roll` と `spine.side` / `chest.side` を逆向きにし、遊脚の膝を 10〜15° 曲げる。

## ポーズ JSON

```json
{
  "name": "point-up",
  "intent": "pointing the right index finger up while explaining",
  "build": { "headsTall": 7.5 },
  "camera": { "view": "facing-lower-left" },
  "joints": {
    "rightShoulder": { "raise": 60, "dir": 35 },
    "rightElbow": { "bend": 105 },
    "rightWrist": { "grip": 100, "point": 1 },
    "head": { "tilt": 6 }
  }
}
```

- **左右（left / right）は常にキャラ自身の左右**。人形では、キャラ自身の左半身が青、右半身が赤で描かれる。
- 書かなかった関節は 0（ほぼ直立）になる。値は角度（度）。
- **持ち物**：`"props": [{ "type": "rifle", "hands": ["right", "left"] }]`（複数可。例：右手に剣、左腕に盾）
  - 種類は `$SKILL/scripts/src/prop-catalog.js` のカタログにある。
    - 銃：rifle、assault-rifle、carbine、smg、shotgun、sniper、lmg、launcher、pistol、revolver
    - 刃物：sword（= sword-1h、片手剣）、dagger、axe、greatsword（= sword-2h、両手剣）、katana
    - 盾：shield（= round-shield）、buckler、kite-shield、tower-shield、energy-shield
    - 長物：rod、staff、spear
  - `hands`：
    - 銃・長物・両手剣は、1つ目の手がグリップを握り、2つ目の手を通る線に沿って置かれる。
    - 両手剣は、1つ目の手が鍔のすぐ下、2つ目の手が柄頭寄り。剣先は1つ目の手の先へ伸びる。
    - 片手剣・短剣・斧は片手のみ。拳の親指側から刃が出る。
    - 盾は片手のみで、その前腕に固定され、表が腕の外側（手の甲側）を向く。
  - `angle`（度）：片手剣・盾を、手の甲の軸で回す。180 で逆手持ち。
  - `length` / `width`：大きさを変える（頭の高さ単位）。
  - 人形では、持ち物は灰色、刃は明るい灰色で描かれ、銃口・刃先・盾の表がオレンジの印になる。説明文には、持ち方・持つ高さ・向きが入る。
  - **盾の表を正面へ向けるには、前腕のひねり（肘の `twist`）が要る。** `sword-shield-ready` の左腕の値を流用すると早い。
- **新しい持ち物**：`{ "base": "rifle", "label": "plasma rifle", "length": 4.4 }` のような定義を、ポーズ JSON の `"propDefs"` か `--props-file <json>`（render.mjs / pose2image.py / frames.py）で渡す。スキル内のカタログは書き換えない。
  - 足りない項目があれば、警告に「missing …」と出る。

| 関節 | パラメータ |
|---|---|
| `root`（全身） | `yaw` 自分の左へ回る(+)、`pitch` 前傾(+)、`roll` 自分の左へ傾く(+)、`lift` 地面からの高さ（頭の高さ単位。ジャンプ用） |
| `spine`（腰）/ `chest`（胸） | `bend` 前屈(+)/反る(-)、`side` 自分の左へ傾く(+)、`twist` 自分の左へひねる(+) |
| `head` | `nod` うつむく(+)、`turn` 自分の左を向く(+)、`tilt` 左肩側へ傾げる(+) |
| `leftShoulder` / `rightShoulder`、`leftHip` / `rightHip` | `raise` 真下からの上げ角（0=下、90=水平、180=真上）、`dir` 上げる方向（0=前、90=自分の外側、180=後ろ、マイナス=体の前を横切る）、`twist` 外旋(+)/内旋(-) |
| `leftElbow` / `rightElbow` | `bend` 曲げ（前へ）、`twist` 前腕のひねり（手のひらを上へ(+)／下へ(-)） |
| `leftKnee` / `rightKnee` | `bend` 曲げ（後ろへ） |
| `leftWrist` / `rightWrist` | `bend` 手のひら側へ(+)、`side` 親指側へ(+)、`grip` 0=開く〜100=握る、`point` 1=人差し指を伸ばす |
| `leftAnkle` / `rightAnkle` | `bend` つま先を上げる(+)/伸ばす(-) |

**カメラ**（`camera`）

- `view` の値：
  - `facing-lower-left` / `facing-lower-right`：斜め上から見下ろす3/4前向き（スプライトの `dl` / `dr`）。
  - `facing-upper-left` / `facing-upper-right`：3/4後ろ向き（スプライトの `ul` / `ur`）。
  - `front`、`back`、`left-profile`、`right-profile`、`three-quarter-left`、`three-quarter-right`
- `azimuth` / `elevation` で角度を直接指定することもできる。`azimuth` はキャラの正面から、キャラ自身の左へ回り込む方向が +。
- `fill`：立ち姿が画面の高さの何割を占めるか（既定 0.82）。`--fill auto` で、キャラ画像の大きさに合わせる。
- `frame`：既定は `auto`（立ちポーズと同じ縮尺で描き、はみ出すときだけ引く）。`fixed` は縮尺を常に固定（`frames.py` はこれを使う）、`fit` は毎回画面いっぱいに収める。

## 便利な使い方

- **素手の歩行・走行のコマ**：`walk-a` と、それを `--mirror` で反転したもの（= `walk-b`）を同じカメラで作る。
- **物を持った歩行のコマ**：`walk-ready-a` / `stand-ready` / `walk-ready-b`（ライフルを両手で低く構える。右肘を後ろ外へ張り、グリップとトリガーの辺りを右腰に密着させ、左手もお腹の前に引き寄せる）を使う。b は `--mirror legs` と同じ内容。
- **反転の種類**：`--mirror`（または `--mirror all`）は全身と持ち物を反転、`--mirror legs` は脚だけ反転する。脚だけの反転では腰のひねりも脚に合わせて反転し、胸で打ち消すので、上半身・腕・持ち物は動かない。
- **剣と盾**：`sword-shield-ready`（片手剣を立て、盾を胸の前に構える）と、その歩き `walk-sword-shield-a/b`（b は脚だけ反転）。両手剣は `greatsword-guard`（中段）。
- **プリセット一覧**：stand、stand-ready、walk-a、walk-b、walk-ready-a、walk-ready-b、sword-shield-ready、walk-sword-shield-a、walk-sword-shield-b、greatsword-guard、run、aim-rifle、hip-fire、wave、point-up、jump、crouch、kneel、hands-on-hips、punch、victory、sit、a-pose
- **テスト**（スキルを改修したとき）：`cd $SKILL/scripts && npm test`

