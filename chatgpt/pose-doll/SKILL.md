---
name: pose-doll
description: 人型キャラクターのポーズ違いや歩行・走行などのゲーム用アニメーション素材を作る。3Dポーズ人形をJSONまたはGUIで動かして参照画像を描き、既存キャラ画像と一緒にChatGPT/Codexの内蔵画像生成へ渡す。「このキャラを走らせて」「この写真のポーズで」「歩行のコマを作って」「ポーズエディタを開いて」、またはOpenPose・深度・マスクの書き出しを求められたときに使う。
---

# ポーズ人形でキャラクター画像を作る

3D人形でポーズと視点を決め、キャラクター参照画像と一緒に画像生成へ渡す。
キャラクターの外見はキャラ画像、体勢とカメラは人形画像から取るよう、画像の役割を区別する。

## 実行環境を確かめる

- `$SKILL` はこのファイルのあるディレクトリ。パスは実際のスキル配置から解決し、固定のインストール先を仮定しない。
- コマンドはユーザーの作業ディレクトリで実行する。スキルのディレクトリに出力や依存パッケージを書き込まない。
- 必須: Node.js 20以上、PlaywrightとChromium。コマ一式とGIFの作成にはPython 3.9以上とPillowも使う。
- まず `node --version`、`python3 --version` と描画コマンドを確かめる。Playwrightがない場合は環境が許す場所に次を導入する。`scripts/` 内で `npm install` すると同梱three.jsが消えるので実行しない。

```bash
npm install --prefix "$HOME/.cache/pose-doll" playwright
npx --prefix "$HOME/.cache/pose-doll" playwright install chromium
```

- 既存のPlaywrightは作業ディレクトリや `POSE_DOLL_PLAYWRIGHT` でも指定できる。利用環境の実行・ファイル・ブラウザ制約を優先する。
- NodeやChromiumを実行できない環境では描画できたと言わない。ポーズJSONを用意し、実行に必要な環境を具体的に伝える。
- 画像生成には、現在の環境で公開されている内蔵画像生成ツール（例: `image_gen`）を使う。ツールの実際の仕様を読み、その入出力に従う。別の `gpt-image` スキルやAPIキーは必須ではない。
- 内蔵ツールがない・参照画像を受け取れない・利用上限の場合は理由を伝え、参照素材を書き出す。外部の有料APIへ自動で切り替えない。

## 1枚作る

1. 全身のキャラクター画像を用意する。ユーザーの添付や既存ファイルを使い、欲しい向きに近い画像を選ぶ。
2. 保存済みの `./pose-doll-poses/<名前>.json`、または `scripts/poses/` のプリセットを選ぶ。修正したJSONは作業ディレクトリに保存する。
3. `camera.view` と `build.headsTall` を合わせる。頭身はリアル寄りなら7〜7.5、デフォルメなら3〜5を目安とし、`intent` に英語でポーズの意図を書く。関節・持ち物・視点の仕様は [pose-format.md](references/pose-format.md) を読む。
4. 描画し、PNGを画像表示ツールで開いて目視確認する。標準出力とsidecar JSONの `description`・`warnings` も読む。手足、持ち物、向きがずれていればJSONを直して描き直す。

```bash
node "$SKILL/scripts/render.mjs" run --view three-quarter-left \
  --heads 5 --export --out pose-doll-out/run.png
```

5. 確認した画像について、内蔵ツール向けのプロンプトと入力順を作る。次のコマンドはAPIを呼ばず、既存画像も変更しない。

```bash
python3 "$SKILL/scripts/chatgpt_request.py" \
  --character /absolute/path/hero.png \
  --sidecar pose-doll-out/run.json --background transparent \
  --out pose-doll-out/run.chatgpt-request.json
```

6. 出力JSONの `tool_args` を読み、内蔵画像生成ツールを呼ぶ。画像1はキャラの外見、画像2はポーズと視点、任意の画像3は既に採用したコマの外見の統一だけに使う。
   - `referenced_image_paths` を受け付けるツールには出力の絶対パスを同じ順で渡す。ツールと実行環境が異なる場合は、ツールが読める場所に参照素材を受け渡してパスを更新する。
   - ローカル画像は生成前に表示して確認する。入力が会話内の画像しかない場合は、実際のツール仕様に従って全参照を含む最小の最近画像数を使う。必要な画像が参照できない場合だけ再添付を求める。ローカルパスと最近画像数を同時に渡さない。
   - 透過指定はツールの透過オプションにも設定する。既存の透明背景は維持する。
   - ツールにない `quality`・`complexity`・モデルIDや `release` コマンドを仮定しない。通常は1案を作る。「本番用」「仕上げて」なら採用画像を参照して仕上げる。
7. 出力の外見、左右、持ち方、接地、透過を確認する。結果を確認できない場合は、その範囲を明記する。既存画像を上書きしない。
8. 内蔵ツールの結果はその環境の正式な方法で表示する。表示や保存のためだけに生成画像を取り直したりダウンロードしたりしない。ファイルが明示的に必要な場合のみ、利用環境の保存手順に従う。

`--consistency /absolute/path/accepted-standing-frame.png` で外見を統一する3枚目を追加できる。
`--extra "She holds the rifle in both hands."` で意図を補足できる。元画像と異なる持ち方に変える場合は変更を明記する。

## アニメーションのコマを作る

1. 先に人形のコマ一式を `--export` で作る。このオプションはAPIを呼ばない。`--export` または `--dry-run` を省略した `frames.py` は外部APIの経路になり、`GPT_IMAGE_SCRIPT` が未設定ならエラーで止まる。内蔵ツールのワークフローでは省略しない。

```bash
python3 "$SKILL/scripts/frames.py" --character '/absolute/path/hero-{view}.png' \
  --frames walk-ready-a,stand-ready,walk-ready-b --views dl,ul --heads 5 \
  --export --name hero-walk
```

2. `pose-doll-out/frames/hero-walk/sheet.jpg` と向きごとの人形GIFを開く。カメラ、縮尺、接地、64pxでの歩幅の見え方を確認してから生成する。
3. `summary.json` の `items` を読む。各 `pose_png` の隣のJSONを `chatgpt_request.py --sidecar` に渡し、キャラ画像の `{view}` を実際の向きに置き換える。
4. 向きごとに立ちコマを先に作り、採用した立ち画像を残りのコマの外見参照にする。ポーズは常にそのコマの人形から取る。後ろ向きでは歩行aを次のコマの外見参照にすると脚までコピーされやすいため避ける。
5. 必要なコマだけ順に内蔵ツールで作る。複数案はユーザーから依頼された場合に作り、失敗したコマだけ修正する。
6. 生成結果がローカルファイルとして利用でき、GIFなどの成果物が必要な場合は次で再生順を確認する。画像が会話内にしかない場合は利用環境の受け渡し方法を使うか、そのまま比較する。GIFを作っていないのに作成済みと報告しない。

```bash
python3 "$SKILL/scripts/review_frames.py" --images /path/walk-a.png /path/stand.png /path/walk-b.png \
  --sequence 0,1,2,1 --out-dir pose-doll-out/review/hero-walk
```

このコマンドは元画像を変更せず、256px・64pxのGIF、比較シート、各コマの外接矩形と足元位置を記録した `review.json` を作る。
絵柄・縮尺・武器・脚の前後を再生順で確認する。足元や大きさがずれた場合は該当コマを修正する。

## ポーズで間違えやすい点

- 左右は常にキャラ自身の左右。人形の左半身は青、右半身は赤。`description` は画像上の左右も説明する。
- 物を持つ歩行の反転は `--mirror legs` / `walk-ready-b` を使う。全身反転すると持ち物が反対の手に移る。
- 後ろ向きの歩行bで脚が重なるのは自然。手前の後ろ脚が前脚を隠す。警告だけで交差を解かず、見える靴底と `description` を確認する。
- 後ろ向きのbがaと同じ脚になった場合は修正し、必要なら `walk-ready-a~picture` や `--uncross` を試す。前者はその向きの絵の上で脚を反転する。
- 体を少し前傾させ、肘を軽く曲げる。頭は前傾を打ち消して視線を戻す。具体的な関節値は [pose-format.md](references/pose-format.md) を読む。
- 人形の色・球関節・素材感が混ざる場合は `--style plain` で描き直す。リクエスト作成スクリプトはsidecarからスタイルを読む。

## エディタ・写真・外部ツール

- GUI、写真からの推定、リギング済みGLB、他ツール向け出力、明示的な外部API利用は [advanced.md](references/advanced.md) を必要なときに読む。
- 出力先は `./pose-doll-out/`（`POSE_DOLL_OUT` で変更可）。保存ポーズは `./pose-doll-poses/`（`POSE_DOLL_POSES` で変更可）。成果物の保存・共有には実行環境のファイル手順を優先する。
