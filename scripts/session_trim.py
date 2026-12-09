#!/usr/bin/env python3
"""session_trim.py — compact session-start files without modifying them.

Borrows claude-token-optimizer (startup-file trimming) but read-only: scans
CLAUDE.md / AGENTS.md / MEMORY.md etc., produces a compact indexed view with
a token budget. Wire it into a SessionStart hook if your agent supports it.

Usage:
  session_trim.py <dir> [--budget 1200] [--files CLAUDE.md,AGENTS.md,MEMORY.md]
                  [--json-report]
"""
import sys
import os
import re
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tokencore import count_tokens, receipt, print_receipt  # noqa: E402
from minify_docs import build as minify_build  # noqa: E402

DEFAULT_FILES = ["CLAUDE.md", "AGENTS.md", "SOUL.md", "IDENTITY.md",
                 "USER.md", "MEMORY.md"]
SKIP_DIRS = {".git", "node_modules", "__pycache__", "dist", "build"}


def collect(root, names):
    found = []
    wanted = {n.lower() for n in names}
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for f in files:
            if f.lower() in wanted:
                found.append(os.path.join(base, f))
    return sorted(found)


def priority(path, root):
    rel = os.path.relpath(path, root).replace("\\", "/").lower()
    if rel.endswith("memory.md"):
        return 0
    if rel.endswith("claude.md") or rel.endswith("agents.md"):
        return 1
    if rel.endswith("identity.md") or rel.endswith("user.md"):
        return 2
    return 3


def build(root, budget=1200, files=None):
    names = files or DEFAULT_FILES
    paths = collect(root, names)
    original = 0
    items = []
    for p in paths:
        text = None
        for enc in ("utf-8-sig", "gbk", "latin-1"):
            try:
                with open(p, encoding=enc) as fh:
                    text = fh.read()
                break
            except UnicodeDecodeError:
                continue
            except OSError:
                break
        if text is None:
            continue
        t, _ = count_tokens(text)
        original += t
        compact, _ = minify_build(text, budget=None)
        rel = os.path.relpath(p, root).replace("\\", "/")
        items.append({"rel": rel, "tokens": t, "compact": compact.strip(),
                      "priority": priority(p, root)})
    items.sort(key=lambda x: (x["priority"], x["rel"]))
    header = f"[session-trim] files=0/{len(items)} budget={budget}\n"
    used = count_tokens(header)[0]
    kept = []
    for it in items:
        block = f"#=== {it['rel']} ({it['tokens']}t) ===\n{it['compact'][:900]}\n"
        tc = count_tokens(block)[0]
        if used + tc > budget:
            continue
        used += tc
        kept.append(block)
    out = header.replace("files=0/", f"files={len(kept)}/") + "\n".join(kept)
    rc = receipt("", out, budget, kept=len(kept), files=len(items))
    rc["original_tokens"] = original
    rc["final_tokens"] = count_tokens(out)[0]
    rc["saved_tokens"] = original - rc["final_tokens"]
    rc["saving_pct"] = round(rc["saved_tokens"] / original * 100, 1) if original else 0.0
    rc["read_only"] = True
    return out, rc


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    args = list(argv)
    root = args.pop(0)
    budget, files = 1200, None
    as_json = "--json-report" in args
    args = [a for a in args if a != "--json-report"]
    if "--budget" in args:
        i = args.index("--budget")
        budget = int(args[i + 1])
        args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
    if "--files" in args:
        i = args.index("--files")
        files = [x.strip() for x in args[i + 1].split(",") if x.strip()]
        args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
    out, rc = build(root, budget, files)
    if as_json:
        print(json.dumps(rc, ensure_ascii=False))
    else:
        print(out)
        print()
        print_receipt(rc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
