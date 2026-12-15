# naoblock-dev

ナオブロックの全プロダクト（咲耶ゲーム・2D/3D組立図・投稿サイト・naoblock.com・kit）で共通に使う、開発の道具置き場です。

## バックログの見張り（PRの見張り）

PRをマージする前に、`docs/BACKLOG.md` の「済み」へ行を移し忘れていないかを見ます。

- 説明に「Backlog 12」→ やる側の表に 12 の行が残っていたら ❌
- 「済み」の表に、このPRの番号（#123）の行がなければ ❌
- B番号がかぶっていたら ❌（マージした後の形で見ます）
- 説明の行の頭に「バックログ対象外」と書いたPR、`docs/BACKLOG.md` だけのPRは見ません

### v2（2026-12-15〜・naoblock B33）：表1つの形も見る

表が1つで「状態」の列（やる／済み／中止）がある形なら、次を見ます。古い上下の表は v1 と同じように見ます（切り替えの間は両方まざるため）。

- 状態は「やる・済み・中止」のどれか
- 並びは「やる → 済み（新しい順）→ 中止」
- 済み・中止の行には日付、済みの行には PR
- 説明の「Backlog 12」の行が「済み」になっているか
- このPRの番号（#123）が、済みの行の PR の欄にあるか
- B番号がかぶっていないか

v1 はそのまま残します（困ったら `@v1` へ戻せる）。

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

## 全プロダクトに同じ直しを入れる（一括PR・naoblock B31）

`tools/bulk_pr.py` が、プロダクト台帳（[naoblock.com/assets/products.json](https://naoblock.com/assets/products.json)・naoblock B32）にある全リポジトリへ、同じ直しを入れて PR を1本ずつ作ります。

```bash
# 1) 直し方をシェルスクリプトに書く（各リポジトリの中で動く。PRODUCT_ID・PRODUCT_ABBR なども使える）
# 2) まずはお試し（差分を見るだけ。push も PR も作らない・跡も残さない）
python3 tools/bulk_pr.py --branch b99-xxx --title "PRの題" --body body.md --apply apply.sh --dry-run
# 3) 良ければ --dry-run を外して流す。--only football,dig で相手をしぼれる
```

- 途中で止まっても、同じコマンドをもう一度流せば続きからやります（push 済みのブランチ・作り済みの PR はそのまま使う。二重に作らない）
- PR 作成が GitHub 側のエラーで落ちたら、少し待って3回までやり直します。エラーでも実は作れていることがあるので、やり直す前に数えます
- 最後に、プロダクトごとの結果を表で出します
