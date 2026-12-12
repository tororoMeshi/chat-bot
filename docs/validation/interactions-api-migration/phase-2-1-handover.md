# Phase 2.1 完了後の引継ぎ

## 状態

- 本番のビルド元は `4d9d4c5054cd6bcac4a14135b391c06d7c7b9d05`。Discordでの受入と稼働確認は [反映記録](../../operations/20261212-interactions-rollout.md) に記載。
- `feature/gemini-interactions-v1` とその追跡先は `4d9d4c5`。作業tree `/home/tororomeshi/github/chat-bot-interactions` に、この引継ぎと反映記録が未追跡で残る。これらの記録は本番イメージのビルド元には含まれない。
- 元tree `/home/tororomeshi/github/chat-bot` の `main` と、そのローカル追跡先 `origin/main` は `0d6c4e7cc5532579f1d524b7e3337fc30e0eb292`。`main` は `4d9d4c5` の祖先。リモートの最新状態は統合直前に再確認する。
- 元treeには `README.md`、`chat-bot/Cargo.toml`、`chat-bot/Cargo.lock`、`chat-bot/src/main.rs` の日時対応差分と、未追跡の `docs/validation/discord-timestamps-20261210/`、`docs/validation/interactions-api-feasibility/` がある。109ファイルの集約SHA-256は `d7d1e63e1404570f2c972278c3b0dff4a23b5ed6c48918ab88b857e659352db9`。集約値はGitの変更済み・未追跡ファイルをパス順に並べ、各パスのバイト列、NUL、各ファイルのSHA-256バイナリを連結してSHA-256を取ったもの。

## mainへの安全な統合案（未実施）

1. 統合前に元treeのHEADと差分、未追跡ファイルの一覧・内容を別の安全な場所へ保存し、復元確認する。追跡済みファイルは `git diff --binary` に加え、ステージ済み差分があれば `git diff --cached --binary` も保存し、未追跡の両検証ディレクトリはファイル内容を含めて別途アーカイブする。秘密情報を含む可能性のある無視対象ファイルは混ぜない。保存後に上記の集約値も再計算する。
2. 現在の未追跡の反映記録と引継ぎをレビューし、統合に含める場合はfeature上で別のドキュメントコミットとして保存する。そのコミットは本番ビルド元 `4d9d4c5` とは区別して記録する。
3. 統合直前にリモートの `main` とfeatureの最新SHA、履歴と差分を確認する。mainが `4d9d4c5` の祖先のままなら、元treeの未コミット差分を触らず、featureからmainへのPRをレビューして統合する方法を推奨する。統合方式にかかわらず、本番で稼働中のコードが `4d9d4c5` に対応していることとドキュメントだけの追加を確認する。
4. 元treeの `main` は未コミット差分があるため、その場でpull、checkout、reset、clean、mergeを実行しない。リモート統合後のローカル同期は、保存物の検証と日時対応を別ブランチへ移す方法を確認してから別途行う。mainが進んでいた場合も自動統合せず差分を再評価する。

この手順は提案であり、main変更、PR作成、統合、pushはまだ行っていない。

## 日時対応の再開

- 日時対応は保存した元treeの差分と `docs/validation/discord-timestamps-20261210/` の検証記録を参照し、Interactions移行後のコミットを基点とする別ブランチ・別worktreeで再実装する。旧差分は移行前の `build_contents` 向けなので、そのまま適用せず内容を移植する。
- 旧差分ではDiscordの `Timestamp`、`chrono`、`format_timestamp`、履歴と現在の質問への時刻追加、JST変換テストを扱う。移行後は `chat-bot/src/main.rs` の `q`、`fetch_history`、`HistoryMessage`、`build_input_steps` を確認し、各発言と質問の境界を保ってテキスト生成箇所へ反映する。モデル出力とユーザー入力の型や既存の先頭Bot発言の扱いも維持する。
- Phase 1成果物 `docs/validation/interactions-api-feasibility/` と移行引継ぎ `docs/validation/interactions-api-migration/README.md` を併せて参照する。日時の表現や実API検証の範囲は改めて確定し、既存の検証結果を再利用する。追加の実API呼び出しや本番反映は別途判断する。
