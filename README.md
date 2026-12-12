# chat-bot

友人同士の小規模なDiscordサーバー向けBotです。Bot専用チャンネルで `/q <質問>` を受け取り、そのチャンネルの直近メッセージと質問をGeminiへ送り、回答をDiscordへ返します。複数サーバー向けの汎用Botではありません。

## 動作とデータの扱い

- `ALLOWED_CHANNEL_ID` で指定した1つのBot専用チャンネルだけで動作します。
- 指定チャンネルの直近メッセージが会話コンテキストとしてGeminiへ送信されます。機密情報を書き込むチャンネルでは使わないでください。
- Bot自身はDBなどへ会話履歴を永続保存しません。Discord上の履歴だけを参照するステートレス構成です。
- 複数人の会話ではDiscord表示名を話者識別に使います。表示名はサーバーニックネーム、グローバル表示名、usernameの順で解決します。
- 質問ごとに Gemini Interactions REST v1 の `POST /v1/interactions` を呼び出します。`model` に `GEMINI_MODEL`、`system_instruction` に人格・応答ルール・Discord表示名による会話形式を指定します。`store: false` と `stream: false` を指定し、`previous_interaction_id` は省略します。
- Discord履歴の発言を古い順に `input` に入れ、現在の質問を末尾に追加します。各発言は1つのStepと `text` Contentで表します。人間・外部Botは `user_input` の `<Discord表示名>: <発言>`、自身のBotの過去回答は `model_output` の本文です。履歴の先頭に連続する自身のBotの回答は省きます。履歴が空なら現在の質問だけを送ります。
- ユーザーごとの5秒クールダウンと最大2件の同時実行制限はプロセス内だけで保持します。再起動するとクールダウン状態は消えます。
- 質問は1,500文字、Discordへの返信は1,900文字までに制限します。人格プロンプトでは140文字以内で回答するよう指示します。
- GeminiへのHTTPリクエストは、応答本文の受信を含めて20秒でタイムアウトします。
- 推論設定はモデルの既定値を使います。3.5 Flash-Liteの既定の思考レベルは `MINIMAL` です。 [Google公式の思考設定](https://ai.google.dev/gemini-api/docs/thinking)
- HTTP成功と `status: completed` を確認し、終端の `model_output` にある `text` Contentを順に連結して返信します。思考・署名・Interaction IDは返信にも次のリクエストにも使いません。空回答や不完全な応答、未知のStepや回答Content、ツール実行要求はエラーとして扱い、Discordでは共通エラーメッセージを返します。

## 構成

- `chat-bot/`: Rust実装、Dockerfile、バイナリへ埋め込むプロンプト
- `yaml/deploy.yaml`: Kubernetes Deployment
- `create-secret.sh`: `.env.secret` からKubernetes Secretをapplyするスクリプト

## 必要な環境変数

以下の変数は起動時に必須です。必須変数が未設定、空文字、不正値の場合は起動に失敗します。

| 変数 | 内容 |
| --- | --- |
| `DISCORD_TOKEN` | Discord Botトークン |
| `GEMINI_API_KEY` | Gemini APIキー |
| `GEMINI_MODEL` | 利用するGeminiモデル名 |
| `ALLOWED_CHANNEL_ID` | Botの利用を許可するDiscordチャンネルID（1件） |
| `CHAT_HISTORY_LIMIT` | Geminiへ渡す履歴件数（1〜20） |
| `RUST_LOG` | ログフィルター（例: `info`） |

## ローカル実行

リポジトリ直下の `.env`、またはシェル環境へ必要な値を設定します。

```dotenv
DISCORD_TOKEN=replace_me
GEMINI_API_KEY=replace_me
GEMINI_MODEL=gemini-3.5-flash-lite
ALLOWED_CHANNEL_ID=123456789012345678
CHAT_HISTORY_LIMIT=5
RUST_LOG=info
```

```bash
cd chat-bot
cargo run
```

Discord Developer PortalではMessage Content Intentを有効にし、Botには対象チャンネルの閲覧、履歴閲覧、メッセージ送信に必要な権限だけを付与してください。

## Format、Lint、テスト

Dockerfileのビルド環境と同じ Rust 1.92 で実行します。

```bash
cd chat-bot
cargo fmt --check
cargo check --locked
cargo test --locked
cargo clippy --all-targets --all-features -- -D warnings
```

`chat-bot/lint.sh` はDocker上でfmt、check、test、clippyを実行し、その後にTrivyによるイメージスキャンを行います。

製品のRust実装を通した実API確認は、承認後に `chat-bot/` から次のテストを1回実行します。既存の無料枠プロジェクトの `GEMINI_API_KEY` をシェル環境に設定します。先頭にBotの回答がある合成履歴を製品コードで変換し、後続のBot回答に含まれる合言葉を返信から取得できることを確認します。HTTP 429 が返った場合は検証を停止します。

```bash
GEMINI_MODEL=gemini-3.5-flash-lite cargo test --locked tests::gemini_live -- --ignored --exact
```

## Dockerビルド

`latest` は使わず、GitコミットSHAやリリース番号など変更しないタグを指定します。

```bash
cd chat-bot
IMAGE_TAG=$(git rev-parse --short HEAD)
docker build -t "tororomeshi/chat-bot:${IMAGE_TAG}" .
```

Docker Hubへ送る場合も固定タグを明示します。スクリプトは `latest` を作成しません。

```bash
./push_to_dockerhub.sh "$IMAGE_TAG"
```

`chat-bot/prompt_q.md` は `include_str!` でバイナリへ埋め込まれます。プロンプトを変更した場合はイメージを再ビルドしてください。

## Kubernetesデプロイ

1. namespaceを用意します。
2. `./generate-env.sh` などでGit管理外の `.env.secret` に `GEMINI_API_KEY` と `DISCORD_TOKEN` を設定します。
3. `./create-secret.sh` を実行します。既存Secretも削除せずapplyで更新されます。
4. `yaml/deploy.yaml` の `SET_IMAGE_TAG` をDockerで付けた固定タグへ、`SET_DISCORD_CHANNEL_ID` をBot専用チャンネルIDへ置換します。必要なら `GEMINI_MODEL` と `CHAT_HISTORY_LIMIT` も更新します。
5. Deploymentを適用します。

```bash
kubectl create namespace chat-bot
./create-secret.sh
kubectl apply -f yaml/deploy.yaml
```

このBotはHTTPサーバーを持たないため、Service、containerPort、HTTPヘルスチェックは不要です。

### 既存環境での Interactions REST v1 への移行

1. 本番反映の承認を得てから、対象のKubernetesコンテキストを確認します。現在のDeploymentのリビジョン、イメージタグ、設定モデルを控えます。
2. 移行差分を含むソースを確定し、未使用の固定タグでイメージをビルドします。[Dockerビルド](#dockerビルド) の手順でDocker Hubへpushします。
3. `yaml/deploy.yaml` のイメージタグとチャンネルIDを実際の値に置換し、`GEMINI_MODEL=gemini-3.5-flash-lite` で適用します。既存の `chat-bot-secrets` を参照します。
4. ロールアウト完了後、対象チャンネルで `/q` を1回実行し、回答とログを確認します。HTTP 429 の場合は確認を停止します。

```bash
kubectl config current-context
kubectl -n chat-bot rollout history deployment/chat-bot
kubectl -n chat-bot get deployment chat-bot -o jsonpath='{.spec.template.spec.containers[?(@.name=="chat-bot")].image}{"\n"}{.spec.template.spec.containers[?(@.name=="chat-bot")].env[?(@.name=="GEMINI_MODEL")].value}{"\n"}'
kubectl apply -f yaml/deploy.yaml
kubectl -n chat-bot rollout status deployment/chat-bot
kubectl -n chat-bot logs deployment/chat-bot --tail=50
```

### 切り戻し

API移行を切り戻す場合は、移行前に控えたDeploymentのリビジョンを指定します。運用するマニフェストにも移行前のイメージタグとモデル設定を反映します。

```bash
kubectl -n chat-bot rollout undo deployment/chat-bot --to-revision=番号
kubectl -n chat-bot rollout status deployment/chat-bot
```

ロールアウト後に `/q` を1回実行し、応答とログを確認します。HTTP 429 の場合は確認を停止します。
