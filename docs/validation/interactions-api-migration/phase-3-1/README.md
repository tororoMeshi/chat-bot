# Phase 3.1 Discord送信日時の実装と引継ぎ

## 作業状態

- ブランチは `feature/interactions-discord-timestamps`、worktree は `/home/tororomeshi/github/chat-bot-interactions-timestamps`、基点は統合済み `a00d925c9b68ea7f0b1f3c2713333d77bcace761`。本番稼働コード `4d9d4c5054cd6bcac4a14135b391c06d7c7b9d05` から基点までは反映記録と引継ぎの追加のみ。
- 元worktree `/home/tororomeshi/github/chat-bot` と旧日時差分・検証成果物は保全済み。Phase 2.2 の統合状態は提示されたSHAと Git 履歴で照合し、Phase 2.1 の引継ぎと本番反映記録を参照した。手元の資料では Phase 2.2 単独の引継ぎファイルを確認できなかった。 [Phase 2.1 引継ぎ](../phase-2-1-handover.md)・[本番反映記録](../../../operations/20261212-interactions-rollout.md)
- 今回の差分は未コミット・未push。本番反映と Gemini の実API検証は未実施。

## 日時の伝達方式

Discordの `Message.timestamp` を履歴と現在の質問から取得し、旧差分の `chrono` による変換を再利用して `2026-12-10T22:00:00+09:00` の形式にそろえる。Discordから取得した履歴を古い順に並べ、履歴上限と先頭の自身のBot回答の除外を適用する。送信する履歴Stepと日時を同じ反復で組み立て、現在の質問を含めて実際の `input` の先頭から1始まりで番号を割り当てる。

最終 `user_input` の第1 text Content に表示名付きの質問本文、第2 text Content に `[Discord message timestamps]` と日時表を置く。履歴の人間・外部Botは従来の `user_input`、自身のBotは本文だけの `model_output` を使う。公式 REST v1 は `input` の Step 配列と `UserInputStep.content` の Content 配列を定義しており、`UserInputStep`、`ModelOutputStep`、`TextContent` に発言ごとの送信日時を渡す専用フィールドはない。1発言を1 Step としたまま、日時を本文と独立に渡せるため、この方式を採用した。 [公式 REST v1 リファレンス](https://aistudio.google.com/api-reference/interactions-api?api-version=v1#Resource:Step)

Rust側はStepの順序、日時表との対応、時刻の形式、本文との分離を保証する。システム指示には日時表の読み方、相対日付は各発言の送信日、現在時刻は質問の送信時刻を基準とする説明を加えた。日時の解釈、根拠が足りない場合の応答、出力に日時や話者の接頭辞を付けるかどうかはモデルの応答で確認する。

人格と回答方針、モデル・推論設定、Discordを正本とする履歴管理、`store: false` と `stream: false`、回答の抽出・異常系処理、20秒のHTTPタイムアウト、Discord返信の1,900文字上限は従来どおり。

## 変更箇所とローカル検証

- `chat-bot/src/main.rs` にDiscord送信日時の取り込み、JST変換、日時表の生成、システム指示の追記とテストを追加。
- `chat-bot/Cargo.toml` と `chat-bot/Cargo.lock` に旧差分と同じ `chrono` の直接依存を追加。
- `chat-bot/tests/fixtures/discord-timestamp-cases.json` に旧検証のA01〜A05とH00を収録。A01〜A05は旧 `cases.json` と一致し、H00の発言本文・話者・時刻は旧 `step-2.2/requests/H00-B.json` と一致する。

Dockerfileと同じ Rust 1.92.0 で以下のコマンドが成功した。通常テストは22件成功、2件は明示実行用のローカル生成テストと既存の実APIスモークテスト。ローカル生成テストはケース名を指定して別途実行し、6件を生成した。

```bash
cd chat-bot
cargo +1.92.0 fmt -- --check
cargo +1.92.0 check --locked
cargo +1.92.0 test --locked
cargo +1.92.0 clippy --locked --all-targets --all-features -- -D warnings
```

DiscordメッセージJSONから編集時刻と区別して送信日時を取得できること、JSTの日付またぎと小数秒の切り捨て、履歴0・5・20件、先頭Bot回答の除外、複数人と外部Botの順序、過去のBot本文の保持、質問と日時表の分離、リクエストJSONを確認した。既存の応答抽出、不完全・空・未知の応答、HTTP異常とタイムアウトのテストも通過した。

## 実API検証用リクエスト

以下は本番と同じ Rust のリクエストビルダーから取得した完全なJSON本文。複数人と外部Bot、本文のみの `model_output`、質問と日時表の分離を一度に見られる例は [A04.json](requests/A04.json)。

| ケース | JSON | 期待する回答 |
| --- | --- | --- |
| A01 | [日付またぎ](requests/A01.json) | 仕事は12月10日 |
| A02 | [経過日数](requests/A02.json) | 3日経過。現在の体調は不明 |
| A03 | [現在時刻](requests/A03.json) | 質問時刻は23時台なので夜 |
| A04 | [複数人・外部Bot](requests/A04.json) | 昨日は晴れ、今日は雨。話者に触れる場合は発言の帰属が正確 |
| A05 | [通常質問](requests/A05.json) | 富士山は約3,776メートル |
| H00 | [履歴に根拠がない質問](requests/H00.json) | 話者と集合時刻は履歴から分からない |

再生成は `chat-bot/` から以下を実行する。

```bash
TIMESTAMP_VALIDATION_REQUEST_DIR=../docs/validation/interactions-api-migration/phase-3-1/requests \
  cargo +1.92.0 test --locked generate_timestamp_validation_requests -- --ignored
```

承認後は `POST /v1/interactions` に各JSONを1回ずつ送信する。上限は6回。各ケースの正答、過去ログに根拠がない断定の有無、不要な日時や話者の接頭辞、内部形式への言及、人格と140文字の回答指示への追従を採点する。HTTP結果、Interactionの状態、本文、経過時間も記録する。

未確認なのはGeminiが日時表を正しく利用するかと、実応答の安定性。A04が直接問うのは天気であり、話者への言及がない回答から全話者を識別できたかは判定できない。実API検証の実施には別途承認が必要。
