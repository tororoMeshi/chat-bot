# Phase 2 Gemini Interactions API 移行の引継ぎ

- 作業ブランチは `feature/gemini-interactions-v1`、基点は `0d6c4e7`、worktree は `/home/tororomeshi/github/chat-bot-interactions`。差分は未コミット。
- 元の worktree `/home/tororomeshi/github/chat-bot` にある日時対応差分、および `docs/validation/` 配下の日時対応・Phase 1 検証成果物は作業前後のSHA-256が一致した。
- Rustの実装と回帰テストは [chat-bot/src/main.rs](../../../chat-bot/src/main.rs)、運用手順は [README.md](../../../README.md)。[P03の回帰テスト用フィクスチャ](../../../chat-bot/tests/fixtures/interactions-p03.json) はPhase 1の保存済み応答と同一。

## 実装

`POST /v1/interactions` のJSONに、設定済みモデル、既存の人格と会話形式の `system_instruction`、Discord履歴と質問の `input`、`store: false`、`stream: false` を指定する。質問ごとにDiscordから履歴を組み立て、`previous_interaction_id` は省く。人間と外部Botは表示名付きの `user_input`、自身のBotの過去回答は本文のみの `model_output`。履歴の先頭に連続する自身のBotの回答は従来どおり省く。各発言は個別のStepとして古い順に送り、質問を末尾に置く。

HTTP成功かつ `status: completed` の応答に限り、終端の `model_output` の `text` Contentを順に連結する。思考・署名・Interaction IDは返信や次のリクエストに使わない。不完全・空・未知のStepや回答Content・ツール要求はDiscordの共通エラー経路へ渡す。既存の20秒タイムアウトと1,900文字の返信上限を適用する。

## ローカル検証

- Dockerfileと同じ Rust 1.92.0 で `cargo fmt --check`、`cargo check --locked`、`cargo test --locked`、`cargo clippy --all-targets --all-features -- -D warnings` が成功。テストは21件成功、実API用1件は実行対象外。
- 作業環境の既定 Rust 1.100.0 でも fmt、check、test が成功。厳格なClippyは基点でも再現するPoiseの `#[poise::command]` 展開の `unreachable_code` で失敗した。この既存警告をコマンド引数で除外したClippyは成功。
- HTTP 500、429、本文受信中のタイムアウトをループバックのHTTPサーバーで確認した。

## 次の工程

- 実API、Git commit・push、Docker Hub push、本番反映は未実施。製品のRust実装で実API確認を行う場合は、README記載の無視テスト `tests::gemini_live` を承認後に1回実行する。先頭に自身のBot回答がある合成履歴で、後続のBot回答に含まれる合言葉を取得する。Discord連携の受入では対象チャンネルで `/q` を1回実行し、返信とログを確認する。429の場合はそこで停止する。
- 日時対応を再開するときは、現在の日時対応差分と検証資料を元のworktreeから参照する。履歴の各発言と現在の質問の境界が `build_input_steps` で保たれるため、日時の表現を追加する場合は発言ごとのテキスト生成箇所を利用できる。
