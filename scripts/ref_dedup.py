#!/usr/bin/env python3
"""ref_dedup.py — reversible repeated-block dedup (sqz idea, Apache-2.0).

Instead of re-sending a tool result / long line the model already saw, emit a
short `§R<n>§` reference. `[REFS]` appendix keeps byte-exact expand possible.

Usage:
  ref_dedup.py pack <file|text> [--min-len 60] [--json-report]
  ref_dedup.py expand <packed text|file>
"""
import sys
import os
import re
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tokencore import load_input, count_tokens, receipt, print_receipt  # noqa: E402

MARKERS = ("§R%s§", "<<R%s>>", "{{REF%s}}")
SEP = "\n[REFS]\n"


def pick_marker(text):
    for m in MARKERS:
        if m % "1" not in text:
            return m
    raise ValueError("no free marker pattern")


def pack(text, min_len=60):
    marker = pick_marker(text)
    trailing = len(text) - len(text.rstrip("\n"))
    lines = text.splitlines()
    seen, refs, out = {}, [], []
    for ln in lines:
        if len(ln) >= min_len and ln in seen:
            rid = seen[ln]
            out.append(marker % str(rid))
        else:
            if len(ln) >= min_len:
                seen[ln] = len(refs) + 1
                refs.append(ln)
            out.append(ln)
    body = "\n".join(out)
    appendix = [f"#marker={marker}", f"#trailing={trailing}"]
    appendix += [f"R{i}={json.dumps(v, ensure_ascii=False)}" for i, v in enumerate(refs, 1)]
    return body + SEP + "\n".join(appendix), len(refs)


def expand(packed):
    if SEP not in packed:
        return packed
    body, ap = packed.split(SEP, 1)
    meta = {}
    refs = {}
    for ln in ap.splitlines():
        if ln.startswith("#"):
            k, _, v = ln[1:].partition("=")
            meta[k] = v
        elif "=" in ln:
            rid, _, raw = ln.partition("=")
            refs[rid] = json.loads(raw)
    marker = meta.get("marker") or (MARKERS[0] % "%s")
    trailing = int(meta.get("trailing", 0))
    def repl(m):
        return refs.get("R" + m.group(1), m.group(0))
    restored = re.sub(re.escape(marker).replace(re.escape("%s"), r"(\d+)"), repl, body)
    return restored + "\n" * trailing


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    cmd = argv[0]
    args = list(argv[1:])
    as_json = "--json-report" in args
    args = [a for a in args if a != "--json-report"]
    min_len = 60
    if "--min-len" in args:
        i = args.index("--min-len")
        min_len = int(args[i + 1])
        args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
    if not args:
        print("missing input")
        return 1
    text = load_input(args[0])
    if cmd == "pack":
        out, n = pack(text, min_len)
        rc = receipt(text, out, reused=n)
        marker = pick_marker(text)
        rc["ref_token_cost"] = sum(count_tokens(marker % str(i))[0] for i in range(1, n + 1))
        if as_json:
            print(json.dumps(rc, ensure_ascii=False))
        else:
            print(out)
            print()
            print_receipt(rc)
        return 0
    if cmd == "expand":
        sys.stdout.write(expand(text))
        return 0
    print("usage: ref_dedup.py pack|expand ...")
    return 1


if __name__ == "__main__":
    sys.exit(main())
