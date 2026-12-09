#!/usr/bin/env python3
"""repo_map.py — compact symbol map with token budget (aider idea, Apache-2.0).

Stdlib-only approximation: Python uses ast; JS/TS use regex. No tree-sitter,
no graph library; ranking is a small deterministic import-graph score.

Usage: repo_map.py <dir> [--budget 1200] [--query Q] [--json-report]
"""
import sys
import os
import re
import json
import ast

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tokencore import count_tokens, term_set, overlap_score, receipt, print_receipt  # noqa: E402

EXTS = {".py", ".js", ".ts", ".jsx", ".tsx"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".workbuddy"}


def collect(root):
    out = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for f in files:
            if os.path.splitext(f)[1] in EXTS:
                out.append(os.path.join(base, f))
    return sorted(out)


def _sig(args):
    names = [a.arg for a in args.args][:6]
    if args.vararg:
        names.append("*" + args.vararg.arg)
    if args.kwarg:
        names.append("**" + args.kwarg.arg)
    return ",".join(names)


def _read_source(path):
    text = None
    for enc in ("utf-8-sig", "gbk", "latin-1"):
        try:
            with open(path, encoding=enc) as fh:
                text = fh.read()
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise OSError("cannot decode: " + path)
    return text


def py_info(path):
    try:
        src = _read_source(path)
        tree = ast.parse(src)
    except Exception:
        return [], []
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports += [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module.split(".")[0])
    defs = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defs.append(f"{node.name}({_sig(node.args)})@L{node.lineno}")
        elif isinstance(node, ast.ClassDef):
            defs.append(f"class {node.name}@L{node.lineno}")
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    defs.append(f"  .{sub.name}({_sig(sub.args)})@L{sub.lineno}")
    return sorted(set(imports)), defs[:24]


def js_info(path):
    try:
        src = _read_source(path)
    except Exception:
        return [], []
    imports = re.findall(r"(?:from|require\()\s*['\"]([\w@./-]+)", src)
    defs = []
    pat = re.compile(
        r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?"
        r"(?:function\s+(\w+)|class\s+(\w+)|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>)"
    )
    for i, ln in enumerate(src.splitlines(), 1):
        m = pat.match(ln)
        if m:
            name = next(g for g in m.groups() if g)
            defs.append(f"{name}@L{i}")
    return sorted(set(x.split("/")[0] for x in imports)), defs[:24]


def rank_files(infos, root, query):
    terms = term_set(query)
    names = {rel: os.path.join(root, rel) for rel in infos}
    inbound = {r: 0 for r in names}
    for rel, (imps, _) in infos.items():
        for imp in imps:
            for target in names:
                if target != rel and (imp in target or imp in os.path.basename(target)):
                    inbound[target] += 1
    scores = {}
    for rel in names:
        base = 1.0 + 0.7 * inbound[rel]
        scores[rel] = base + 6.0 * overlap_score(rel, terms)
    for _ in range(3):
        scores = {
            rel: 1.0 + 0.4 * inbound[rel] * scores[rel] + 6.0 * overlap_score(rel, terms)
            for rel in names
        }
    return scores


def build(root, budget=1200, query=""):
    files = collect(root)
    infos = {}
    for p in files:
        rel = os.path.relpath(p, root).replace("\\", "/")
        imps, defs = py_info(p) if p.endswith(".py") else js_info(p)
        infos[rel] = (imps, defs)
    scores = rank_files(infos, root, query)
    ranked = sorted(infos, key=lambda r: (-scores[r], r))
    header = f"[repo-map] budget={budget} files=0/{len(infos)} q={query or '-'}\n"
    used = count_tokens(header)[0]
    lines = []
    for rel in ranked:
        imps, defs = infos[rel]
        line = rel
        if imps:
            line += "|imp:" + ",".join(imps[:6])
        if defs:
            line += "|def:" + ",".join(defs[:8])
        tc = count_tokens(line + "\n")[0]
        if used + tc > budget:
            continue
        used += tc
        lines.append(line)
    out = header.replace("files=0/", f"files={len(lines)}/") + "\n".join(lines)
    return out, len(lines), len(infos)


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    args = list(argv)
    root = args.pop(0)
    budget, query, as_json = 1200, "", False
    for flag in ("--budget", "--query"):
        if flag in args:
            i = args.index(flag)
            v = args[i + 1]
            args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
            if flag == "--budget":
                budget = int(v)
            else:
                query = v
    if "--json-report" in args:
        as_json = True
    text, kept, total = build(root, budget, query)
    rc = receipt("", text, budget, kept=kept, files=total)
    original = 0
    for p in collect(root):
        try:
            original += count_tokens(_read_source(p))[0]
        except OSError:
            pass
    rc["original_tokens"] = original
    rc["saved_tokens"] = original - rc["final_tokens"]
    rc["saving_pct"] = round(rc["saved_tokens"] / original * 100, 1) if original else 0.0
    if as_json:
        print(json.dumps(rc, ensure_ascii=False))
    else:
        print(text)
        print()
        print_receipt(rc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
