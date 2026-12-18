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
t "【新】決まりどおり"        0 "Backlog 2"    10 '["a.js"]' new_good.md
t "【新】まだ やる のまま"     1 "Backlog 3"    10 '["a.js"]' new_good.md
t "【新】このPRの行がない"     1 "Backlog 2"    11 '["a.js"]' new_good.md
t "【新】番号なしでもPRの行があれば通る" 0 "なおした" 5 '["a.js"]' new_good.md
t "【新】並びが逆"             1 "Backlog 2"    10 '["a.js"]' new_order.md
t "【新】状態の言葉が違う"     1 "Backlog 2"    10 '["a.js"]' new_state.md
t "【新】済みが新しい順でない" 1 "Backlog 2"    10 '["a.js"]' new_date.md
t "【新】Bがかぶっている"      1 "Backlog 2"    10 '["a.js"]' new_dup.md
t "【要約】長くても止めない"   0 "Backlog 2"    10 '["a.js"]' new_summary_long.md
w=$(cd test && PR_BODY="" PR_NUMBER=1 PR_FILES='["new_summary_long.md"]' BACKLOG_PATH=new_summary_long.md python3 /tmp/nbdev_guard.py 2>&1)
if echo "$w" | grep -q "::warning::B3：要約が"; then ok=$((ok+1)); echo "✅ 【要約】60字超で注意（BACKLOGだけのPRでも）"; else ng=$((ng+1)); echo "❌ 【要約】注意が出ない"; echo "$w"; fi
if echo "$w" | grep -q "::warning::B2"; then ng=$((ng+1)); echo "❌ 短い要約に注意が出た"; else ok=$((ok+1)); echo "✅ 【要約】短いものには出さない"; fi
echo "---- ✅ $ok ／ ❌ $ng"; [ $ng = 0 ]
