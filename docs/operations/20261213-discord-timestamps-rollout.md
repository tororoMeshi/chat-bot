# Discord日時対応 本番反映記録

2026年12月13日、Kubernetesコンテキスト `default`、namespace `chat-bot` のDeployment `chat-bot` に日時対応を反映した。2026年12月14日にDiscordでのユーザー受入確認が成功した。

| 項目 | 反映前 | 反映後 |
| --- | --- | --- |
| Deploymentリビジョン | 20 | 21 |
| イメージ | `tororomeshi/chat-bot:20261212-interactions-4d9d4c5` | `tororomeshi/chat-bot:20261213-timestamps-bc7c54d@sha256:f0e5caa3cdd9871ae6445200ca9bbdd751c23f355f37b9d64a9cd2d652f075c9` |
| Podのイメージダイジェスト | `sha256:95bca9a1069a8366e985a20cfeacf44779701183d65a69925244c2a3428de89b` | `sha256:f0e5caa3cdd9871ae6445200ca9bbdd751c23f355f37b9d64a9cd2d652f075c9` |
| モデル | `gemini-3.5-flash-lite` | `gemini-3.5-flash-lite` |

- ビルド元コミットは `bc7c54d3d8038681ac2a56ba8a970fc5408664bc`。コミットから取り出した `chat-bot/` を `linux/amd64` 向けにビルドし、上記固定タグをDocker Hubにpushした。OCIインデックスのダイジェストは上記のとおり、linux/amd64マニフェストは `sha256:3b81e2262f3dfeb46267efb2f0d622de65fc57860e78de7c6f7c245d6e63c5d8`。
- 反映前はPod Ready、再起動0回。反映後はロールアウト完了、Pod `chat-bot-c7b7cfbbb-x4zx2` がReady、再起動0回。起動ログで `discord connected` を確認し、確認時のログに警告・エラー・panicはなかった。
- Pod仕様からイメージを除いて計算したSHA-256は変更前後とも `30a132f883a72f65d8a0fc0d79d9d6b9db611c277271a6ccb103cf30c18a3b40`。既存のモデル、推論設定、Secret参照、チャンネル設定、履歴件数、人格、ステートレス設計を維持した。
- Rust 1.92.0で `cargo fmt -- --check`、`cargo check --locked`、`cargo test --locked`、`cargo clippy --locked --all-targets --all-features -- -D warnings` が成功。通常テストは22件成功、2件は明示実行用のため除外。現行コードで6件の検証リクエストを再生成し、Phase 3.1の保存データとバイト単位で一致した。追加の実APIテストは行わず、Phase 3.2・3.2.1の結果を採用した。
- コミット対象41ファイルを主要なAPIキー、トークン、秘密鍵、秘密情報の代入パターンで検査し、該当なし。旧worktreeと既存の検証成果物は変更していない。

## Discord受入確認

2026年12月14日20:32 JSTに `/q ところで今何時頃？` を送信し、20:33 JSTに「もう、20時32分よ。時計くらい自分で見なさいよね！夜更かししてると置いていくんだから、ちゃんとするのよ。」との回答を得た。ユーザーは送信時刻に沿った回答、人格の維持、不要な日時表や話者プレフィックスがないことを確認した。

受入後、Pod `chat-bot-c7b7cfbbb-x4zx2` のログに20:32:59 JSTのコマンド受理を確認。過去24時間のログに警告・エラー・panicはなく、Deploymentはリビジョン21、Ready 1/1、Pod再起動0回。稼働イメージのダイジェストは上記と一致した。

## 切り戻し

日時対応に起因する障害が確認された場合は、反映直前のリビジョン20へ戻す。

```bash
kubectl --context default -n chat-bot rollout undo deployment/chat-bot --to-revision=20
kubectl --context default -n chat-bot rollout status deployment/chat-bot --timeout=120s
```

その後、PodのReady状態、イメージ、モデル、Discord接続ログを確認する。根拠のない回答など既存モデルの品質課題は、今回の日時対応に起因する不具合と区別する。Phase 3.2.1の比較は小規模な観測であり、原因や発生率を確定するものではない。
