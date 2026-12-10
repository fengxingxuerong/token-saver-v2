#!/usr/bin/env python3
"""install.py — install token-saver-v2 as a WorkBuddy skill in one command.

Usage:
  python install.py [--target DIR] [--hooks] [--dry-run]
  python install.py --uninstall [--target DIR] [--keep-hooks]
  python install.py --version

What it does:
  1. Picks the skills directory of the app that owns this checkout
     (~/.workbuddy-ai/skills, falling back to ~/.workbuddy/skills).
  2. Copies the skill there, skipping .git and caches, and reports the version
     change when an older copy is already installed.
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


def read_version(root):
    """Version of a skill copy, or None if it predates VERSION."""
    try:
        with open(os.path.join(root, "VERSION"), encoding="utf-8") as fh:
            return fh.read().strip() or None
    except OSError:
        return None


def version_note(old, new, existed):
    """Distinguish a fresh install from an upgrade of a pre-VERSION copy."""
    if not existed:
        return f"new install {new}" if new else "new install"
    if not old:
        return f"upgrade (pre-2.1) -> {new}" if new else "reinstall"
    if not new or old == new:
        return f"reinstall {old}"
    return f"upgrade {old} -> {new}"


def uninstall(dest, keep_hooks=False):
    """Remove an installed copy, after unhooking it.

    The SKILL.md guard matters: without it a mistyped --target would rmtree a
    directory that was never ours.
    """
    if not os.path.isdir(dest):
        print("not installed:", dest)
        return 1
    if not os.path.isfile(os.path.join(dest, "SKILL.md")):
        print("refusing: no SKILL.md at", dest, "\n这不是本技能的安装目录，未删除任何文件。")
        return 2
    if not keep_hooks:
        installer = os.path.join(dest, "scripts", "install_hooks.py")
        if os.path.isfile(installer):
            h = subprocess.run([sys.executable, installer, "--uninstall"],
                               capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            print((h.stdout or h.stderr).strip())
    shutil.rmtree(dest)
    print("removed:", dest)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", help="skills directory to install into")
    ap.add_argument("--hooks", action="store_true",
                    help="also register automatic hooks (modifies settings.json)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--keep-hooks", action="store_true",
                    help="with --uninstall: leave hook entries in settings.json")
    ap.add_argument("--version", action="store_true")
    args = ap.parse_args(argv)

    if args.version:
        print(f"token-saver {read_version(ROOT) or 'unknown'}")
        return 0

    dest = pick_target(args.target)
    if args.uninstall:
        print("target :", dest)
        return uninstall(dest, args.keep_hooks)

    print("source :", ROOT)
    print("target :", dest)
    if os.path.abspath(dest) == os.path.abspath(ROOT):
        print("\n这已经是安装位置，无需重复安装。")
        return 0
    if args.dry_run:
        print("\n[dry-run] 未写入任何文件")
        return 0

    before = read_version(dest)
    existed = os.path.isdir(dest) and bool(os.listdir(dest))
    n = copy_tree(dest)
    print(f"copied : {n} files")
    print("version:", version_note(before, read_version(ROOT), existed))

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
    print(f'  · 卸载：python install.py --uninstall --target "{os.path.dirname(dest)}"')
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
