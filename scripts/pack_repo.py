#!/usr/bin/env python3
"""pack_repo.py — pack a repo for LLM context with ignore rules + token budget.

Borrows repomix (MIT): per-file token count + compact pack; aider (Apache-2.0):
symbol-only mode; tokenfold (Apache-2.0): hard budget + receipt.

Usage:
  pack_repo.py <dir> [--budget 12000] [--query Q] [--include '*.py,*.md']
               [--exclude 'node_modules,dist'] [--symbols] [--max-file-tokens 8000]
               [--strict] [--json-report]
"""
import sys
import os
import re
import json
import fnmatch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tokencore import (  # noqa: E402
    count_tokens, term_set, overlap_score, receipt, print_receipt, log_receipt,
)
from repo_map import py_info, js_info  # noqa: E402

SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".workbuddy", ".idea"}


def wanted(rel, include, exclude):
    name = os.path.basename(rel)
    for pat in exclude:
        if pat and (fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(name, pat) or pat in rel.split(os.sep)):
            return False
    if include:
        return any(fnmatch.fnmatch(name, p) or fnmatch.fnmatch(rel, p) for p in include)
    return True


def collect(root, include, exclude):
    out = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP and not d.startswith(".")]
        for f in files:
            if f.startswith("."):
                continue
            full = os.path.join(base, f)
            rel = os.path.relpath(full, root).replace("\\", "/")
            if wanted(rel, include, exclude):
                out.append((rel, full))
    return sorted(out)


def symbol_body(full):
    if full.endswith(".py"):
        imps, defs = py_info(full)
    else:
        imps, defs = js_info(full)
    bits = []
    if imps:
        bits.append("import: " + ",".join(imps[:10]))
    if defs:
        bits.append("defs: " + ",".join(defs[:16]))
    return "\n".join(bits) if bits else "(no symbols)"


def build(root, budget=None, query="", include=None, exclude=None,
          symbols=False, max_file_tokens=8000):
    include = include or []
    exclude = exclude or []
    items = collect(root, include, exclude)
    terms = term_set(query)
    data = []
    original = 0
    for rel, full in items:
        # Blind test found GBK files were silently skipped (data loss in packs).
        # Try encodings in order; only truly unreadable files are skipped.
        raw = None
        for enc in ("utf-8-sig", "gbk", "latin-1"):
            try:
                with open(full, encoding=enc) as fh:
                    raw = fh.read()
                break
            except UnicodeDecodeError:
                continue
            except OSError:
                break
        if raw is None:
            continue
        tc = count_tokens(raw)[0]
        original += tc
        if tc > max_file_tokens:
            continue
        body = symbol_body(full) if symbols else raw
        score = 6.0 * overlap_score(rel + " " + body[:600], terms)
        score += 1.5 if rel.lower().startswith("readme") else 0.0
        score += 0.8 if os.path.splitext(rel)[1] in (".py", ".js", ".ts", ".tsx") else 0.0
        score -= 0.35 * min(tc, 4000) / 1000.0
        data.append({"rel": rel, "body": body, "tokens": tc, "score": score})
    data.sort(key=lambda d: (-d["score"], d["rel"]))
    header = f"[pack] root={os.path.abspath(root)} budget={budget} files=0/{len(data)}\n"
    tree = "tree: " + "|".join(d["rel"] for d in sorted(data, key=lambda x: x["rel"])) + "\n"
    used = count_tokens(header + tree)[0]
    keep = []
    for d in data:
        block = f"\n#==== {d['rel']} ({d['tokens']}t) ====\n{d['body']}\n"
        tc = count_tokens(block)[0]
        if budget is not None and used + tc > budget:
            continue
        used += tc
        keep.append((d, block))
    out = header.replace("files=0/", f"files={len(keep)}/") + tree + "".join(b for _, b in keep)
    return out, len(keep), len(data), original


def _split(s):
    return [x.strip() for x in s.split(",") if x.strip()] if s else []


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    args = list(argv)
    root = args.pop(0)
    budget = None
    query = ""
    include = exclude = []
    symbols = "--symbols" in args
    as_json = "--json-report" in args
    strict = "--strict" in args
    args = [a for a in args if a not in ("--symbols", "--json-report", "--strict")]
    max_file = 8000
    for flag in ("--budget", "--query", "--include", "--exclude", "--max-file-tokens"):
        if flag in args:
            i = args.index(flag)
            v = args[i + 1]
            args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
            if flag == "--budget":
                budget = int(v)
            elif flag == "--query":
                query = v
            elif flag == "--include":
                include = _split(v)
            elif flag == "--exclude":
                exclude = _split(v)
            elif flag == "--max-file-tokens":
                max_file = int(v)
    out, kept, total, original = build(root, budget, query, include, exclude, symbols, max_file)
    rc = receipt("", out, budget, kept=kept, files=total, symbols=symbols)
    rc["original_tokens"] = original
    rc["final_tokens"] = count_tokens(out)[0]
    rc["saved_tokens"] = original - rc["final_tokens"]
    rc["saving_pct"] = round(rc["saved_tokens"] / original * 100, 1) if original else 0.0
    log_receipt(rc, "pack_repo")
    if as_json:
        print(json.dumps(rc, ensure_ascii=False))
    else:
        print(out)
        print()
        print_receipt(rc)
    if strict and budget is not None and rc["final_tokens"] > budget:
        print(f"error: packed output {rc['final_tokens']}t > budget {budget}t. "
              "Try --symbols, narrower --include/--exclude, or raise --budget.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
