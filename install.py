#!/usr/bin/env python3
"""install.py — install token-saver-v2 as a WorkBuddy skill in one command.

Usage:
  python install.py [--target DIR] [--hooks] [--dry-run]

What it does:
  1. Picks the skills directory of the app that owns this checkout
     (~/.workbuddy-ai/skills, falling back to ~/.workbuddy/skills).
  2. Copies the skill there, skipping .git and caches.
  3. Runs the quality gate from the INSTALLED copy, so a broken install is
     reported here instead of the next time you need it.
  4. Optionally registers the automatic hooks (--hooks), pointing at the
     installed copy rather than this checkout.

Nothing outside the target directory is touched unless you pass --hooks.
"""
import argparse
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
NAME = "token-saver-v2"
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".idea"}


def candidates():
    home = os.path.expanduser("~")
    env = os.environ.get("WORKBUDDY_SKILLS_DIR")
    out = [env] if env else []
    out += [
        os.path.join(home, ".workbuddy-ai", "skills"),
        os.path.join(home, ".workbuddy", "skills"),
    ]
    return [p for p in out if p]


def pick_target(explicit=None):
    """Prefer the app whose config dir already exists, so the skill lands where
    the running app actually scans. Installing into the other product's folder
    is indistinguishable from not installing at all."""
    if explicit:
        return os.path.join(os.path.abspath(explicit), NAME)
    for base in candidates():
        cfg = os.path.dirname(base)
        if os.path.isdir(base) or os.path.isfile(os.path.join(cfg, "settings.json")):
            return os.path.join(base, NAME)
    return os.path.join(candidates()[-1], NAME)


def copy_tree(dest):
    copied = 0
    for root, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        rel = os.path.relpath(root, ROOT)
        target_dir = dest if rel == "." else os.path.join(dest, rel)
        os.makedirs(target_dir, exist_ok=True)
        for f in files:
            if f.endswith((".pyc", ".pyo")):
                continue
            shutil.copy2(os.path.join(root, f), os.path.join(target_dir, f))
            copied += 1
    return copied


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--target", help="skills directory to install into")
    ap.add_argument("--hooks", action="store_true",
                    help="also register automatic hooks (modifies settings.json)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    dest = pick_target(args.target)
    print("source :", ROOT)
    print("target :", dest)
    if os.path.abspath(dest) == os.path.abspath(ROOT):
        print("\n这已经是安装位置，无需重复安装。")
        return 0
    if args.dry_run:
        print("\n[dry-run] 未写入任何文件")
        return 0

    n = copy_tree(dest)
    print(f"copied : {n} files")

    gate = os.path.join(dest, "tests", "gate.py")
    print("\n验证安装（跑门禁）...")
    proc = subprocess.run([sys.executable, gate], cwd=dest,
                          capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    tail = (proc.stdout or "").strip().splitlines()
    print("\n".join(tail[-3:]) if tail else "(no output)")
    ok = proc.returncode == 0
    print("gate   :", "PASS" if ok else "FAIL")

    # Show the effect, not just a green light. A stranger who sees only
    # "GATE: PASS" has no idea whether the thing does anything.
    print("\n试跑一次（把本说明压到 800 token）...")
    demo = subprocess.run(
        [sys.executable, os.path.join(dest, "scripts", "fit.py"),
         os.path.join(dest, "README.md"), "--budget", "800", "--query", "安装"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env={**os.environ, "TOKEN_SAVER_NO_LOG": "1"},
    )
    receipt_line = [l for l in (demo.stdout or "").splitlines() if l.startswith("[receipt]")]
    print(receipt_line[-1] if receipt_line else "(演示跳过)")

    if args.hooks:
        installer = os.path.join(dest, "scripts", "install_hooks.py")
        print("\n注册 hooks（备份后追加）...")
        h = subprocess.run([sys.executable, installer], capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        print((h.stdout or h.stderr).strip())
        ok = ok and h.returncode == 0

    print("\n下一步：")
    print("  · 重开会话后本技能自动可用（技能列表按会话加载）")
    if not args.hooks:
        print("  · 想让它无需触发词自动生效：")
        print(f'    python "{os.path.join(dest, "scripts", "install_hooks.py")}"')
    print(f'  · 卸载：删除 "{dest}"')
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
