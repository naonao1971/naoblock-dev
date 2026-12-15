#!/usr/bin/env python3
"""全プロダクトに同じ直しを入れて、リポジトリごとに PR を作る（バックログ naoblock B31）。

相手にするリポジトリは、プロダクト台帳（naoblock.com/assets/products.json・B32）から読む。

使い方:
  python3 tools/bulk_pr.py --branch b99-xxx --title "PRの題" --body body.md --apply apply.sh [--only football,dig] [--dry-run]

  --apply   各リポジトリの作業場所（worktree）の中で動かすシェルスクリプト。
            環境変数 PRODUCT_ID・PRODUCT_NAME・PRODUCT_ABBR・PRODUCT_REPO が入る。
            何も変えなかったリポジトリは飛ばす。
  --body    PR の説明のファイル。{abbr}・{name}・{id} はプロダクトごとに置き換える。
  --dry-run 直しを当てて差分を見せるだけ。push も PR も作らない。
  --only    台帳の id で相手をしぼる（カンマ区切り）。
  --ledger  台帳の場所（既定は https://naoblock.com/assets/products.json。手元のファイルも可）。

途中で止まっても、もう一度同じコマンドを流せば続きからやる:
  - ブランチがもう GitHub にあれば、作り直さずにそれを使う
  - PR がもうあれば、新しく作らずにその URL を出す
  - PR 作成が GitHub 側のエラー（GraphQL: Something went wrong など）で落ちたら、少し待って3回までやり直す

手元の ~/dev/<repo> を使う（無ければ /tmp に clone する）。作業場所は /tmp/bulkpr/<branch>/<repo>。
"""
import argparse, json, os, shutil, subprocess, sys, time, urllib.request

OWNER = "naonao1971"
DEV = os.path.expanduser("~/dev")


def sh(*cmd, cwd=None, check=True, env=None):
    r = subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd[:3])}…: {(r.stderr or r.stdout).strip()[-300:]}")
    return r.stdout.strip()


def load_ledger(src):
    if src.startswith("http"):
        # 何も名乗らないと Cloudflare に 403 で断られる（12/15）ので、ふつうの名前を付ける
        req = urllib.request.Request(f"{src}?v={int(time.time())}", headers={"User-Agent": "Mozilla/5.0 (bulk_pr)"})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
    else:
        data = json.load(open(src, encoding="utf-8"))
    return data["products"]


def repo_dir(repo):
    d = os.path.join(DEV, repo)
    if os.path.isdir(os.path.join(d, ".git")):
        return d
    d = os.path.join("/tmp/bulkpr/_clones", repo)
    if not os.path.isdir(d):
        os.makedirs(os.path.dirname(d), exist_ok=True)
        sh("gh", "repo", "clone", f"{OWNER}/{repo}", d, "--", "-q")
    return d


def remote_has_branch(repo, branch):
    return bool(sh("git", "ls-remote", "--heads", f"https://github.com/{OWNER}/{repo}", branch, check=False))


def find_pr(repo, branch):
    out = sh("gh", "pr", "list", "-R", f"{OWNER}/{repo}", "--head", branch, "--state", "all",
             "--json", "url,state", "-q", '.[]|"\\(.url) \\(.state)"', check=False)
    return out.splitlines()[0] if out else None


def create_pr(repo, base, branch, title, body_file):
    for i in range(3):
        r = subprocess.run(["gh", "pr", "create", "-R", f"{OWNER}/{repo}", "--base", base, "--head", branch,
                            "--title", title, "--body-file", body_file], text=True, capture_output=True)
        if r.returncode == 0:
            return r.stdout.strip().splitlines()[-1]
        # エラーでも実は作れていることがある（11/23・12/15 の教訓）。先に数える
        time.sleep(5 * (i + 1))
        got = find_pr(repo, branch)
        if got:
            return got.split()[0]
    raise RuntimeError(f"PR を作れませんでした: {(r.stderr or r.stdout).strip()[-200:]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--branch", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--body", required=True)
    ap.add_argument("--apply", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--ledger", default="https://naoblock.com/assets/products.json")
    a = ap.parse_args()

    apply = os.path.abspath(a.apply)
    body_tpl = open(a.body, encoding="utf-8").read()
    products = load_ledger(a.ledger)
    if a.only:
        want = set(a.only.split(","))
        unknown = want - {p["id"] for p in products}
        if unknown:
            sys.exit(f"台帳にない id: {', '.join(sorted(unknown))}")
        products = [p for p in products if p["id"] in want]

    root = f"/tmp/bulkpr/{a.branch}"
    os.makedirs(root, exist_ok=True)
    results = []
    for p in products:
        repo, base = p["repo"], p["branch"]
        try:
            pr = find_pr(repo, a.branch)
            if pr:
                results.append((p, "PRあり", pr.split()[0]))
                continue
            src = repo_dir(repo)
            w = os.path.join(root, repo)
            if os.path.isdir(w):
                sh("git", "worktree", "remove", "--force", w, cwd=src, check=False)
                shutil.rmtree(w, ignore_errors=True)
            sh("git", "worktree", "prune", cwd=src)
            if remote_has_branch(repo, a.branch):
                # 前に push まで済んでいる。作り直さずにそのまま PR へ
                sh("git", "fetch", "-q", "origin", f"{a.branch}:refs/remotes/origin/{a.branch}", cwd=src)
                sh("git", "worktree", "add", "-q", "--detach", w, f"origin/{a.branch}", cwd=src)
                stat = "（push 済みのものを使用）"
            else:
                sh("git", "fetch", "-q", "origin", base, cwd=src)
                sh("git", "branch", "-D", a.branch, cwd=src, check=False)
                sh("git", "worktree", "add", "-q", "-b", a.branch, w, f"origin/{base}", cwd=src)
                env = dict(os.environ, PRODUCT_ID=p["id"], PRODUCT_NAME=p["name"],
                           PRODUCT_ABBR=p.get("abbr", ""), PRODUCT_REPO=repo)
                r = subprocess.run(["bash", apply], cwd=w, env=env, text=True, capture_output=True)
                if r.returncode != 0:
                    raise RuntimeError(f"apply が失敗: {(r.stderr or r.stdout).strip()[-200:]}")
                sh("git", "add", "-A", cwd=w)
                if not sh("git", "status", "--porcelain", cwd=w):
                    results.append((p, "変更なし", ""))
                    continue
                stat = sh("git", "diff", "--cached", "--shortstat", cwd=w)
                if a.dry_run:
                    results.append((p, "お試し", stat))
                    print(f"\n===== {repo} =====\n" + sh("git", "diff", "--cached", cwd=w)[:3000])
                    # お試しは跡を残さない（作業場所と手元のブランチを片付ける）
                    sh("git", "worktree", "remove", "--force", w, cwd=src, check=False)
                    sh("git", "branch", "-D", a.branch, cwd=src, check=False)
                    continue
                sh("git", "commit", "-qm", f"{a.title}\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>", cwd=w)
                sh("git", "push", "-q", "-u", "origin", a.branch, cwd=w)
            if a.dry_run:
                results.append((p, "お試し", stat))
                continue
            bf = os.path.join(root, f"{repo}.body.md")
            open(bf, "w", encoding="utf-8").write(
                body_tpl.replace("{abbr}", p.get("abbr", "")).replace("{name}", p["name"]).replace("{id}", p["id"]))
            results.append((p, "PR作成", create_pr(repo, base, a.branch, a.title, bf) + f" {stat}"))
        except Exception as e:  # 1つ失敗しても残りは続ける。最後にまとめて出す
            results.append((p, "失敗", str(e)))

    print("\n| プロダクト | リポジトリ | 結果 | |\n| --- | --- | --- | --- |")
    for p, s, info in results:
        print(f"| {p['name']} | {p['repo']} | {s} | {info} |")
    if any(s == "失敗" for _, s, _ in results):
        print("\n失敗したものがあります。直してから同じコマンドをもう一度流せば、続きからやります。")
        sys.exit(1)


if __name__ == "__main__":
    main()
