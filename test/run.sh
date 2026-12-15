#!/bin/bash
# 本体（ワークフローに埋め込んだPython）を取り出して、手元で試す。 使い方: bash test/run.sh
cd "$(dirname "$0")/.."
ruby -ryaml -e 'y=YAML.load_file(".github/workflows/backlog-guard.yml"); s=y["jobs"]["backlog"]["steps"].last["run"]; puts s[/<<.PY.\n(.*)\nPY/m,1]' > /tmp/nbdev_guard.py
ok=0; ng=0
t() { # 名前 期待(0/1) 本文 番号 ファイル バックログ
  out=$(cd test && PR_BODY="$3" PR_NUMBER="$4" PR_FILES="$5" BACKLOG_PATH="$6" python3 /tmp/nbdev_guard.py 2>&1); r=$?
  if [ "$r" = "$2" ]; then ok=$((ok+1)); echo "✅ $1"; else ng=$((ng+1)); echo "❌ $1（終了コード $r）"; echo "$out"; fi
}
t "済みに移した"            0 "Backlog 2"    10 '["a.js","good.md"]' good.md
t "やる側に残っている"      1 "Backlog 1"    10 '["a.js","good.md"]' good.md
t "済みにPR番号がない"      1 "Backlog 2"    11 '["a.js","good.md"]' good.md
t "古い書き方も読む"        1 "バックログ #1" 10 '["a.js"]' good.md
t "Bがかぶっている"         1 "Backlog 2"    10 '["a.js"]' dup.md
t "バックログ対象外"        0 "バックログ対象外" 99 '["a.js"]' dup.md
t "説明文の中の対象外は通さない" 1 "これはバックログ対象外ではない" 99 '["a.js"]' good.md
t "BACKLOGだけのPR"         0 "" 99 '["good.md"]' good.md
t "ファイルが無い"          0 "Backlog 1" 99 '["a.js"]' none.md
echo "---- ✅ $ok ／ ❌ $ng"; [ $ng = 0 ]
