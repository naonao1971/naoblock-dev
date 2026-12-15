#!/usr/bin/env python3
"""docs/BACKLOG.md の上下の表（スプリント・バックログ・済み）を、1つの表に作り直す（naoblock B33）。

新しい形: | B | 状態 | やること | なぜ | 価値 | 見積もり | 日付 | PR |
  - 状態は「やる・済み・中止」。並びは やる（スプリント→バックログの順のまま）→ 済み（新しい順）→ 中止
  - 表は今の「バックログ」の表があった場所に置く。空になったスプリント・済みの見出しは消す
  - 「| # | やりたいこと |」で始まる表と「| 日付 | … | やったこと |」の表だけを直す（ほかの表はさわらない）
  - 中身が空っぽの行（| | — | | — | | など）は捨てる

使い方: python3 tools/backlog_one_table.py docs/BACKLOG.md   （その場で書き換える）
  直す前と後で行の数（空っぽの行を除く）が同じかを確かめ、違えば書き換えずに止まる。
  もう新しい形（「状態」の列がある）なら何もしない。
"""
import re, sys

HEAD = ["B", "状態", "やること", "なぜ", "価値", "見積もり", "日付", "PR"]
NOTE = "> 2026-12-15〜（naoblock B33）表は1つ。作業が済んだら行を移さずに「状態」を「済み」に書き換え、日付と PR を書く。並びは「やる（作る順）→ 済み（新しい順）→ 中止」。中止の理由は「なぜ」の後ろに「→中止：〜」"


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_sep(c):
    return all(re.fullmatch(r":?-+:?", x) for x in c)


def tables(lines):
    """(見出しの行番号, 表の始まり, 終わり, 見出しの列, 行のリスト) を順に返す"""
    out, sec_at, i = [], None, 0
    while i < len(lines):
        if lines[i].startswith("## "):
            sec_at = i
        if lines[i].strip().startswith("|"):
            s = i
            while i < len(lines) and lines[i].strip().startswith("|"):
                i += 1
            rows = [cells(l) for l in lines[s:i]]
            rows = [r for r in rows if not is_sep(r)]
            out.append((sec_at, s, i, rows[0], rows[1:]))
            continue
        i += 1
    return out


def empty(r):
    return all(x in ("", "—", "-") for x in r)


def main(path):
    text = open(path, encoding="utf-8").read()
    lines = text.split("\n")
    ts = tables(lines)
    if any("状態" in t[3] for t in ts):
        print(f"{path}: もう新しい形です（何もしません）")
        return 0
    todo_t = [t for t in ts if len(t[3]) > 1 and t[3][0] == "#" and "やりたいこと" in t[3][1]]
    done_t = [t for t in ts if "日付" in t[3] and "やったこと" in t[3]]
    if not todo_t and not done_t:
        sys.exit(f"{path}: 直す表が見つかりません")

    def col(h, name):
        return next((i for i, x in enumerate(h) if name in x), -1)

    def g(r, i):
        return r[i] if 0 <= i < len(r) else ""

    new_rows, before = [], 0
    # やる：スプリント → バックログ（ファイルの上からの順のまま）
    for _, _, _, h, rows in todo_t:
        iWhy, iVal, iSize = col(h, "なぜ"), col(h, "価値"), col(h, "見積もり")
        for r in rows:
            if empty(r):
                continue
            before += 1
            new_rows.append([g(r, 0), "やる", g(r, 1), g(r, iWhy), g(r, iVal), g(r, iSize), "", ""])
    # 済み：新しい順（同じ日は今の並びのまま）
    done = []
    for _, _, _, h, rows in done_t:
        iDay, iB, iWhat, iSize, iPr = col(h, "日付"), col(h, "B"), col(h, "やったこと"), col(h, "見積もり"), col(h, "PR")
        for k, r in enumerate(rows):
            if empty(r):
                continue
            before += 1
            done.append((g(r, iDay), k, [g(r, iB) or "—", "済み", g(r, iWhat), "", "", g(r, iSize), g(r, iDay), g(r, iPr)]))
    done.sort(key=lambda x: (x[0], -x[1]), reverse=True)
    new_rows += [d[2] for d in done]

    if len(new_rows) != before:
        sys.exit(f"{path}: 行の数が合いません（前 {before} → 後 {len(new_rows)}）。書き換えません")

    table = ["| " + " | ".join(HEAD) + " |", "| " + " | ".join(["---"] * len(HEAD)) + " |"]
    table += ["| " + " | ".join(r) + " |" for r in new_rows]

    # 置く場所：「バックログ」の見出しの表（なければ最初の やる の表、なければ済みの表）
    main_t = next((t for t in todo_t if t[0] is not None and "バックログ" in lines[t[0]]), None) or (todo_t or done_t)[0]
    drop = sorted(todo_t + done_t, key=lambda t: t[1], reverse=True)
    for t in drop:
        s, e = t[1], t[2]
        lines[s:e] = (["@@TABLE@@"] if t is main_t else ["@@DROP@@"])
    # 空っぽになった見出し（中身が空行と @@DROP@@ だけ）を消す
    out, i = [], 0
    while i < len(lines):
        if lines[i].startswith("## "):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("## ") and not lines[j].startswith("# "):
                j += 1
            body = [l for l in lines[i + 1:j] if l.strip() and l != "@@DROP@@"]
            if not body:
                i = j
                continue
            out.append(lines[i])
            i += 1
            continue
        out.append(lines[i])
        i += 1
    res = []
    for l in out:
        if l == "@@DROP@@":
            continue
        if l == "@@TABLE@@":
            res += [NOTE, ""] + table
            continue
        res.append(l)
    s = re.sub(r"\n{3,}", "\n\n", "\n".join(res))
    # 確かめ：書いたあとの表の行の数
    after = len([l for l in s.split("\n") if re.match(r"^\| .* \| (やる|済み|中止) \|", l)])
    if after != before:
        sys.exit(f"{path}: 書いたあとの行の数が合いません（前 {before} → 後 {after}）。書き換えません")
    open(path, "w", encoding="utf-8").write(s)
    print(f"{path}: 表を1つにしました（やる {sum(r[1] == 'やる' for r in new_rows)}・済み {len(done)}・合計 {before} 行、前後で同じ）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "docs/BACKLOG.md"))
