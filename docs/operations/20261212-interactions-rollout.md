# Gemini Interactions API 本番反映記録

2026年12月12日 11:31 JSTに、Kubernetesコンテキスト `default`、namespace `chat-bot` のDeployment `chat-bot` に反映した。Discordでの受入確認は同日11:53 JSTに完了した。

| 項目 | 反映前 | 反映後 |
| --- | --- | --- |
| Deploymentリビジョン | 19 | 20 |
| イメージ | `tororomeshi/chat-bot:20261210-gemini35-407107ca9d92` | `tororomeshi/chat-bot:20261212-interactions-4d9d4c5` |
| 稼働イメージダイジェスト | `sha256:8930dc12d28737c85040006e483c0d6e71f4d2a0e7fa2d65ea5c8448d691d8ad` | `sha256:95bca9a1069a8366e985a20cfeacf44779701183d65a69925244c2a3428de89b` |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | `gemini-3.5-flash-lite` |

- ビルド元はコミット `4d9d4c5054cd6bcac4a14135b391c06d7c7b9d05`。コミットの `chat-bot/` を `linux/amd64` 向けにビルドし、上記の固定タグをpushした。Podのダイジェストはpush結果と一致した。
- 前工程の照合記録にあるローカルキーと、Deploymentが参照する `chat-bot-secrets` のキーが一致することを値を出力せず確認。SecretのUIDは `e263eba9-2571-4fe0-a166-f602486632d0`、resourceVersionは `83837120`。既存のチャンネル、履歴件数5、Secret参照を維持した。
- Rust 1.92.0でREADME記載の `tests::gemini_live` を合成会話で1回実行し、1件成功。自動リトライなし。
- 反映前はPod Ready 1/1、再起動0。反映後はロールアウト完了、新Pod Ready 1/1、再起動0、起動ログで `discord connected` を確認し、エラー・警告・panicはなかった。
- 元worktreeの未コミット・未追跡ファイル109件の集約SHA-256は反映前後とも `d7d1e63e1404570f2c972278c3b0dff4a23b5ed6c48918ab88b857e659352db9`。mainと日時対応・Phase 1成果物は変更していない。

## Discord受入と稼働確認

- 2026年12月12日11:53 JSTにユーザーがDiscordで `/q` を実行し、質問に沿った自然な返信、人格の維持、不要なメタデータや会話形式の混入がないことを確認した。
- 新Pod `chat-bot-cf69f49c8-l2swf` のログに11:53:48 JSTの `q command accepted` を確認。返信内容の評価はユーザーによるDiscord上の確認に基づく。
- 確認時、Deploymentはリビジョン20、Ready 1/1。新PodはReady、再起動0回、稼働イメージダイジェストは上記のpush結果と一致し、モデルは `gemini-3.5-flash-lite`。
- 11:51:39 JSTにDiscord GatewayのWebSocket切断が記録されたが、自動再接続後の11:51:40 JSTに `Resumed`、その後に上記 `/q` の受理と正常な返信を確認した。切断の原因は未特定。
- 元worktreeの未コミット・未追跡ファイルは再確認時も109件、集約SHA-256は上記と一致した。

mainへの統合手順と日時対応の再開事項は [引継ぎ](../validation/interactions-api-migration/phase-2-1-handover.md) に整理した。HTTP 429は一時的な外部サービスの問題として扱う。

## 切り戻し

移行に起因する障害が確認された場合は、移行直前のリビジョン19へ戻す。これは旧モデルへ戻すリビジョン18とは異なる。

```bash
kubectl --context default -n chat-bot rollout undo deployment/chat-bot --to-revision=19
kubectl --context default -n chat-bot rollout status deployment/chat-bot --timeout=120s
```

その後、対象PodのReady状態、イメージ、モデル、Discord接続ログを確認する。
