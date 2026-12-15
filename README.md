# naoblock-dev

ナオブロックの全プロダクト（咲耶ゲーム・2D/3D組立図・投稿サイト・naoblock.com・kit）で共通に使う、開発の道具置き場です。

## バックログの見張り（PRの見張り）

PRをマージする前に、`docs/BACKLOG.md` の「済み」へ行を移し忘れていないかを見ます。

- 説明に「Backlog 12」→ やる側の表に 12 の行が残っていたら ❌
- 「済み」の表に、このPRの番号（#123）の行がなければ ❌
- B番号がかぶっていたら ❌（マージした後の形で見ます）
- 説明の行の頭に「バックログ対象外」と書いたPR、`docs/BACKLOG.md` だけのPRは見ません

### 使い方（各リポジトリ）

`caller/backlog-guard.yml` を `.github/workflows/backlog-guard.yml` に、`caller/pull_request_template.md` を `.github/pull_request_template.md` に置くだけです。

```yaml
jobs:
  backlog:
    uses: naonao1971/naoblock-dev/.github/workflows/backlog-guard.yml@v1
```

バックログの場所が違うときは `with: { backlog_path: 別の場所.md }`。

### 直すとき

1. `main` で本体（`.github/workflows/backlog-guard.yml`）を直し、`bash test/run.sh` で手元テスト
2. どれか1本のリポジトリで `@main` を指して試す（全部が一度に止まらないように）
3. 良ければ版の札を付ける。決まりが今と同じ向きなら `v1` を付け替え、決まりが変わるなら `v2` を作って順に乗り換え

本体はスクリプトをワークフローの中に埋め込んでいます。こうすると `@v1` で呼べば中身も必ず v1 になり、版がずれません。
