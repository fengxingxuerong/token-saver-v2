#!/usr/bin/env python3
"""install_hooks.py — register token-saver-v2 hooks into WorkBuddy.

Enables automatic, non-triggered token management: hooks run on every prompt
submit and before every context compaction, without the user saying "省token".

Safe by design:
  - APPENDS to existing hooks; never overwrites other hooks (e.g. hindsight).
  - Deduplicates by marker: only replaces this skill's own entries.
  - Backs up settings.json before any write.
  - --uninstall removes only this skill's entries.
  - --dry-run prints the plan without writing.

Usage:
  python scripts/install_hooks.py [--settings PATH] [--dry-run]
  python scripts/install_hooks.py --uninstall [--settings PATH]
"""
import argparse
import json
import os
import shutil
import sys
import datetime

MARKER = "token-saver-v2"
HOOKS_DIR = os.path.dirname(os.path.abspath(__file__))
HOOKS = {
    "UserPromptSubmit": "hook_prompt_guard.py",
    "PreCompact": "hook_precompact.py",
}


def default_settings():
    """Pick the config dir of the app that actually loaded this skill.

    A hook command points at this skill's absolute path, so it must be
    registered in the same product that loaded it. Hardcoding ~/.workbuddy put
    the hooks in a different app's settings.json on machines that run both
    WorkBuddy and WorkBuddy AI — the hooks silently never fired.
    """
    root = os.path.dirname(HOOKS_DIR)  # <config>/skills/token-saver-v2
    parts = root.replace("\\", "/").split("/")
    if "skills" in parts:
        cfg = os.path.normpath("/".join(parts[:parts.index("skills")]))
        if cfg and os.path.isdir(cfg):
            return os.path.join(cfg, "settings.json")
    home = os.path.expanduser("~")
    for name in (".workbuddy-ai", ".workbuddy"):
        p = os.path.join(home, name, "settings.json")
        if os.path.isfile(p):
            return p
    return os.path.join(home, ".workbuddy-ai", "settings.json")


def hook_command(script_name):
    # Quote paths with spaces; use sys.executable for a stable interpreter.
    py = '"' + sys.executable + '"'
    sc = '"' + os.path.join(HOOKS_DIR, script_name) + '"'
    return py + " " + sc


def is_ours(entry):
    if not isinstance(entry, dict):
        return False
    cmd = str(entry.get("command", ""))
    return MARKER in cmd or any(str(entry.get("command", "")).endswith(s) for s in HOOKS.values())


def install(settings_path, dry_run=False):
    data = {}
    if os.path.isfile(settings_path):
        with open(settings_path, encoding="utf-8") as fh:
            data = json.load(fh)
    hooks = data.setdefault("hooks", {})
    changed = []
    for event, script in HOOKS.items():
        groups = hooks.setdefault(event, [])
        # Remove only our own previous registrations (idempotent re-install).
        kept_groups = []
        for g in groups:
            if not isinstance(g, dict):
                kept_groups.append(g)
                continue
            if not isinstance(g.get("hooks"), list):
                # Unknown/flat shape (e.g. {"command": ...}): preserve verbatim
                # rather than silently deleting someone else's hook.
                kept_groups.append(g)
                continue
            entries = [e for e in g.get("hooks", []) if not is_ours(e)]
            if entries:
                g = dict(g)
                g["hooks"] = entries
                kept_groups.append(g)
        new_entry = {
            "type": "command",
            "command": hook_command(script),
            "timeout": 10,
        }
        # Attach to first standard group if present; else create one.
        # matcher="" = all. Unknown-shape groups are left untouched above.
        std = next((i for i, g in enumerate(kept_groups)
                    if isinstance(g, dict) and isinstance(g.get("hooks"), list)),
                   None)
        if std is not None:
            kept_groups[std] = dict(kept_groups[std])
            kept_groups[std]["hooks"] = list(kept_groups[std]["hooks"]) + [new_entry]
        else:
            kept_groups.append({"matcher": "", "hooks": [new_entry]})
        hooks[event] = kept_groups
        changed.append(event)

    if dry_run:
        print("[dry-run] would register hooks for:", ", ".join(changed))
        print(json.dumps({k: hooks[k] for k in changed}, ensure_ascii=False, indent=2))
        return 0

    if os.path.isfile(settings_path):
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = settings_path + ".bak-" + stamp
        shutil.copy2(settings_path, backup)
        print("backup ->", backup)
    with open(settings_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print("installed hooks:", ", ".join(changed))
    print("settings:", settings_path)
    return 0


def uninstall(settings_path, dry_run=False):
    if not os.path.isfile(settings_path):
        print("settings not found:", settings_path)
        return 1
    with open(settings_path, encoding="utf-8") as fh:
        data = json.load(fh)
    hooks = data.get("hooks", {})
    removed = []
    for event in HOOKS:
        groups = hooks.get(event, [])
        kept = []
        hit = False
        for g in groups:
            if not isinstance(g, dict) or not isinstance(g.get("hooks"), list):
                kept.append(g)
                continue
            entries = g.get("hooks", [])
            remaining = [e for e in entries if not is_ours(e)]
            if len(remaining) != len(entries):
                hit = True
            if remaining:
                ng = dict(g)
                ng["hooks"] = remaining
                kept.append(ng)
        hooks[event] = kept
        if hit:
            removed.append(event)

    if dry_run:
        print("[dry-run] would remove our hooks from:", ", ".join(removed) or "(none)")
        return 0
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = settings_path + ".bak-" + stamp
    shutil.copy2(settings_path, backup)
    print("backup ->", backup)
    with open(settings_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print("removed hooks from:", ", ".join(removed) or "(none)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--settings", default=default_settings())
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    if args.uninstall:
        return uninstall(args.settings, args.dry_run)
    return install(args.settings, args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
