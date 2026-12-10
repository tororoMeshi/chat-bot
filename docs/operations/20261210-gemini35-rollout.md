# Gemini 3.5 Flash-Lite 本番反映記録

2026年12月10日 22:24 JSTにKubernetesコンテキスト `default` の `chat-bot` namespaceで反映を確認した。Deploymentは `chat-bot`。

| 項目 | 反映前 | 反映後 |
| --- | --- | --- |
| Deploymentリビジョン | `18` | `19` |
| イメージ | `tororomeshi/chat-bot:6e48b39` | `tororomeshi/chat-bot:20261210-gemini35-407107ca9d92` |
| 稼働Podのイメージダイジェスト | `sha256:f63d139d8dfc43e24744b950ad6c2dcc40c59a81a0679072a31d5647a4ff0ec7` | `sha256:8930dc12d28737c85040006e483c0d6e71f4d2a0e7fa2d65ea5c8448d691d8ad` |
| `GEMINI_MODEL` | `gemini-2.5-flash-lite` | `gemini-3.5-flash-lite` |

- イメージとモデルIDを同時に更新した。既存Secret `chat-bot-secrets` を使用し、反映前後でSecretのUIDとリソースバージョンは同一。課金設定は従来どおり。
- ビルド元は `b317f62` に今回のBotソース差分を適用したスナップショット。旧イメージと同じ `linux/amd64` でビルドした。固定タグが未使用であることを確認し、push後にレジストリと稼働Podのダイジェストが一致した。
- ロールアウト完了後、Ready 1/1、再起動0回、新Podの `discord connected` を確認した。旧リビジョン18のReplicaSetは保持されている。
- `cargo fmt`、`cargo check`、`cargo build`、Dockerビルドが成功。通常テスト16件と、本番Secretを使った合成会話の実APIテストが3.5と2.5で各1件成功。厳格なClippyは着手前と同じPoiseマクロの `unreachable_code` 1件で失敗し、その警告だけを除外した実行は成功した。
- 運用者がDiscord上で正常に会話できることを確認した。利用時の無料枠の余裕と過去に観測したHTTP 429は、実利用で経過を確認する。 [移行前の検証記録](../validation/gemini-20261207/README.md)

## 切り戻し

モデルだけを2.5 Flash-Liteへ戻す場合。

```bash
kubectl --context default -n chat-bot set env deployment/chat-bot GEMINI_MODEL=gemini-2.5-flash-lite
```

イメージも戻す場合。リビジョン18に旧イメージと2.5 Flash-Liteの設定が含まれる。

```bash
kubectl --context default -n chat-bot rollout undo deployment/chat-bot --to-revision=18
```

操作後にロールアウトとDiscord接続ログを確認する。

```bash
kubectl --context default -n chat-bot rollout status deployment/chat-bot --timeout=120s
kubectl --context default -n chat-bot logs deployment/chat-bot --tail=50
```

同じ設定で運用を継続する場合は、運用マニフェストにも選択したモデルとイメージを反映する。

## 復元用の保存物

リポジトリの `.git/gemini35-migration-20261210/` に保存した。

| ファイル | 内容 |
| --- | --- |
| `pre-change.patch`、`base-commit.txt` | 着手時の未コミット差分と基点。基点から作成した別の作業ツリーで `git apply` できる |
| `deployment-before.json`、`deployment-history-before.txt`、`rollback-replicaset.json` | 反映前のDeploymentとリビジョン18 |
| `chat-bot-6e48b39.tar`、`rollback-image-sha256.txt` | 旧イメージのローカルアーカイブとチェックサム。アーカイブは `docker image load -i` で復元できる |
| `release.patch`、`release-source-sha256.txt` | 本番ビルドに使用したBotソースの差分とチェックサム |
| `deployment-after.json`、`running-pod.json`、`startup-after.log` | ロールアウト後のDeployment、稼働Pod、起動ログ |

Hydrogenの報告を含む事前検証資料、実測ログ、計測スクリプトは検証ディレクトリに保存した。 [事前検証資料](../validation/gemini-20261207/README.md)
