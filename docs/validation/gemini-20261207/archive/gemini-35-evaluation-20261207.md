# Gemini 3.5 Flash-Lite 移行事前検証

2026-12-07 JST。判定は **条件付きで移行候補、承認保留**。速度と20回の基本応答は基準内。品質比較は現行モデルが429を返し未完了。計測スクリプトは usageMetadata を主要なトークン数に絞って記録しており、全フィールドの記録も未完了。

## 比較計測

前回 `/tmp/gemini-compare-20261207.cCLGev/probe.py` を流用。短文は富士山の標高、Bot相当は現行プロンプトと会話履歴を含む同じ質問。1条件・1モデル5回、交互順序、各回5秒間隔。現行はデフォルト設定、候補は `thinkingLevel=MINIMAL`、`includeThoughts=false`。非ストリーミングの応答完了時間。2026-12-07 00:21:09〜00:22:58 JST。

|条件|モデル|成功|中央値|最大|HTTP|modelVersion|
|---|---|---:|---:|---:|---|---|
|短文|2.5 Flash-Lite|5/5|0.708秒|0.778秒|200|gemini-2.5-flash-lite|
|短文|3.5 Flash-Lite|5/5|0.526秒|1.354秒|200|gemini-3.5-flash-lite|
|Bot相当|2.5 Flash-Lite|5/5|0.727秒|0.949秒|200|gemini-2.5-flash-lite|
|Bot相当|3.5 Flash-Lite|5/5|0.772秒|1.061秒|200|gemini-3.5-flash-lite|

全20件は回答あり、finishReason=STOP、標高3776mを含む。中央値の候補/現行は短文0.74倍、Bot相当1.06倍。小標本のため運用時の遅延分布は保証できない。個別の日時・時間・HTTP・modelVersion・トークン数は `/tmp/results.jsonl`。前回ログ `/tmp/gemini-compare-20261207.cCLGev/results.jsonl` は維持。前回は2.5が10/10で200、Hydrogenは200が3、503が5、HTTP応答なしが2。

記録済み usageMetadata は `promptTokenCount`, `candidatesTokenCount`, `thoughtsTokenCount`, `totalTokenCount`, `cachedContentTokenCount` のうち応答に存在したもののみ。完全な usageMetadata は上記20件では復元できない。追加品質検証3件は完全な usageMetadata を記録。

## 品質

候補に実プロンプトを使い、人格指示、雑談、複数ターン文脈を各1回検証。3件とも200。励ましではツンデレ口調と「アンタ」、雨の日の雑談ではココアの提案、文脈では土曜日・京都・抹茶を正しく反映。励ましに「バカ」や身体接触の表現があり、許容できる人格か運用者の確認が必要。詳細と完全な usageMetadata は `/tmp/gemini-35-quality-candidate-results.jsonl`。

品質比較の最初の2.5呼び出しは429で、そこで現行側への試行を停止した。原因・リセット時刻は取得できていない。従って現行との品質優劣や長期的な無料枠の余裕は未判定。429の記録は `/tmp/gemini-35-quality-results.jsonl`。品質試験は上記20回とは別の4リクエスト（2.5が1件、3.5が3件）。

## 実装と無料枠

現作業ツリーの `chat-bot/src/main.rs` の `Config::from_env` と `gemini_generation_config` はHydrogenのみ思考レベルを設定するため、3.5指定時もMINIMALを送れる分岐とバリデーション、テストが必要。既存の `systemInstruction`、`contents`、レスポンス処理、`includeThoughts=false` は今回の試験で利用可能。通常モデルのHTTPタイムアウトは20秒で、10秒受入基準そのものを強制しない。`yaml/deploy.yaml` と `README.md` のモデル・思考レベル説明も移行時に更新対象。これらは既存の未コミット作業を含む作業ツリーの調査結果であり、本番稼働バイナリとの差は未確認。

[Google公式料金表](https://ai.google.dev/gemini-api/docs/pricing) は3.5 Flash-Liteの無料枠の入力・出力を無料と掲載。今回利用したプロジェクトの無料枠状態は依頼者が確認済みという前提で、今回の200応答だけでは課金状態を独立に証明できない。レート上限はモデルごと・プロジェクトごとに変わり得る。[モデル情報](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite)、[thinking設定](https://ai.google.dev/gemini-api/docs/thinking)。

## 再現と引継ぎ

元キーは環境変数 `GEMINI_API_KEY` または既存 `.env.secret` から取得し、値はログに出力しない。現在の `/tmp/gemini-35-recheck-probe.py` と元スクリプトが必要。既存ログを上書きしないよう、新しい空ディレクトリを作り `GEMINI_PROBE_OUTPUT_DIR=/path/to/new-dir python3 /tmp/gemini-35-recheck-probe.py` を実行する。`results.jsonl` は排他作成。品質用 `/tmp/gemini-35-quality.py` も結果を排他作成するため、実行先名を変更して再実行する。いずれもAPI枠を消費する。

次作業は429の原因と無料枠余裕の確認後、現行モデルの品質3条件と完全な usageMetadata の再計測を計画し、人格表現を評価すること。再計測には追加のAPI呼び出しが必要。移行実装・本番反映は今回未実施であり、反映には別途承認が必要。全ファイルが `/tmp` にあるため、引継ぎ前に必要な場所へ保管すること。
