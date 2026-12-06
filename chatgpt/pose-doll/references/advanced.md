# 追加のワークフロー

## GUIでポーズを作る

作業ディレクトリで次をバックグラウンド起動する。

```bash
node "$SKILL/scripts/server.mjs" --port 5178
```

サーバーは `127.0.0.1` にのみ待ち受ける。ローカル実行時は `http://localhost:5178` を案内する。
クラウド実行ではユーザーのlocalhostとは別なので、このURLで開けると案内しない。利用環境に認められたプレビュー機能がある場合だけ使い、なければローカル実行かJSONの受け渡しを案内する。
「プロジェクトに保存」で `pose-doll-poses/<名前>.json` に保存される。「JSONを保存」のダウンロードも使える。
作業を終え、継続利用が不要なら起動したサーバーを止める。

## 写真から推定する

ユーザーの参考写真、または利用を許された写真を使う。Pythonの追加依存はMediaPipeとPillow。

```bash
python3 "$SKILL/scripts/photo2pose.py" /path/reference.jpg --heads 5
```

初回に約30MBのモデルがキャッシュへ取得される。推定後の `*.compare.jpg` を表示して写真と人形を比較する。
奥行き、肩の傾き、胴体のひねりを直し、推定されない握り・持ち物・intentを補う。以降は通常の描画と内蔵画像生成を使う。

## リギング済みGLBを使う

既存のリギング済みGLBがある場合だけ `render.mjs --model /path/character.glb` で人形の代わりに使う。
`chatgpt_request.py` はsidecarの `render.model` を読み、3Dモデル用のプロンプトを選ぶ。
指の骨がない場合は握りを文章で補足し、床に触れるポーズは接地を確認する。
新たに有料の3Dモデルを作る場合はユーザーからその利用が指定されたときだけ対応する。
`meshy_rig.py` はまず `--yes` なしで見積もりを確認し、費用を伝えて承認を得た範囲で実行する。

## 他の画像生成ツールに渡す

```bash
node "$SKILL/scripts/render.mjs" run --export --out-dir pose-doll-out/export
```

人形PNG、OpenPose画像・関節JSON、深度、マスク、プロンプトが出力される。
複数コマは `frames.py --export` を使い、生成された `EXPORT.md` と比較シートを確認する。
OpenPoseや深度は対応するControlNet等で使う。ChatGPTの内蔵ツールがこれらを構造的な制御入力として受け取れるとは仮定しない。

## 既存の外部API用CLIを使う場合

`pose2image.py` と `frames.py` の生成機能は互換用に同梱している。内蔵画像生成ツールは呼ばない。
この配布物は、ほかの環境向けに導入されたgpt-imageスキルを自動では探さない。`GPT_IMAGE_SCRIPT` が未設定なら、生成はエラーで止まる。
ユーザーがこのAPI経路を明示的に選んだ場合だけ、別途用意した画像生成スクリプトを `GPT_IMAGE_SCRIPT=/absolute/path/gpt_image.py` で指定し、そのスクリプトの仕様とキー管理に従う。
`frames.py --export` / `--dry-run` と `pose2image.py --dry-run` はAPIを呼ばないが、後者は描画まで行う。
旧CLIの品質値やモデル名をChatGPT内蔵ツールに渡さない。
