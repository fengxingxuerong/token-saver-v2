#!/usr/bin/env python3
"""minify_docs.py — SKF-like structured doc compression (llm-min.txt idea, MIT).

Lossy but LLM-readable: headings become D/G definitions, bullets become item
sets, anchors become a glossary, and a short [DECODE] guide is appended.
Not byte-exact; never use where facts/payloads must stay verbatim.

Usage:
  minify_docs.py <file|text> [--budget N] [--query Q] [--no-glossary]
                 [--json-report]
"""
import sys
import os
import re
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tokencore import (  # noqa: E402
    load_input, count_tokens, receipt, print_receipt, log_receipt, ANCHOR_RE,
    quality_score, term_set, is_anchor_line, overlap_score,
)

DECODE = "[DECODE]|D=定义 G=组 [Type]=小节 {..}=条目项; GLOSS=术语锚点; 未列项按原文省略。\n"


def parse_sections(text):
    sections = []
    cur = None
    for raw in text.splitlines():
        ln = raw.strip()
        if not ln:
            continue
        m = re.match(r"^#{1,6}\s+(.*)", ln)
        if m:
            cur = {"title": m.group(1).strip(), "items": []}
            sections.append(cur)
            continue
        if ln.startswith("```"):
            continue
        if cur is None:
            cur = {"title": "root", "items": []}
            sections.append(cur)
        if re.match(r"^([-*]|\d+\.)\s", ln):
            item = re.sub(r"^([-*]|\d+\.)\s+", "", ln)
        else:
            item = ln
        if len(item) > 220:
            item = item[:220] + "…"
        cur["items"].append(item)
    return [s for s in sections if s["title"] or s["items"]]


def rank_items(items, terms):
    """Order a section's items so query hits and anchors survive the per-section cap.

    Taking the first N blindly dropped facts that sat past the cap (实测 53.3%
    lived at index 12 of an 18-item section and was silently deleted).
    """
    scored = []
    for i, it in enumerate(items):
        score = 10.0 * overlap_score(it, terms) + (3.0 if is_anchor_line(it) else 0.0)
        scored.append((-score, i))
    scored.sort()
    return [items[i] for _, i in scored]


def build(text, budget=None, query="", glossary=True, max_stubs=6):
    sections = parse_sections(text)
    if not sections:
        sections = [{"title": "root", "items": [text.strip()[:220]]}]
    terms = term_set(query)
    order = sorted(range(len(sections)),
                   key=lambda i: (-quality_score(" ".join(sections[i]["items"]), terms, None), i))
    defs = []
    for rank, i in enumerate(order[:999], 1):
        s = sections[i]
        items = list(dict.fromkeys(rank_items(s["items"], terms)))[:12]
        body = ";".join(x.replace("|", "/") for x in items)
        defs.append((i, f"D{rank:03d}:G{rank:03d}[Sec] \"{s['title'][:60]}\" {{{body}}}"))
    anchors = []
    if glossary:
        for a in ANCHOR_RE.findall(text):
            a = a.strip("`")
            if a not in anchors:
                anchors.append(a)
        anchors = anchors[:24]
    header = f"#MIN|defs=0/{len(defs)}|gloss={len(anchors)}\n"
    used = count_tokens(header + DECODE)[0]
    kept = []
    kept_idx = set()
    for i, d in defs:
        tc = count_tokens(d + "\n")[0]
        if budget is not None and used + tc > budget:
            continue
        used += tc
        kept.append(d)
        kept_idx.add(i)
    # Anchor lines from dropped sections, so a fact in a section that did not fit
    # is not silently lost.
    stubs = []
    for i, _ in defs:
        if i in kept_idx:
            continue
        for item in sections[i]["items"]:
            if is_anchor_line(item) and len(item) <= 160 and item not in stubs:
                stubs.append(item)
        if len(stubs) >= max_stubs:
            break
    stubs = stubs[:max_stubs]
    stub_line = ""
    for s in stubs:
        line = "STUB|" + s.replace("|", "/").replace("\n", " ") + "\n"
        if budget is not None and used + count_tokens(line)[0] > budget:
            break
        used += count_tokens(line)[0]
        stub_line += line
    gloss_line = "GLOSS|" + ",".join(anchors) + "\n" if anchors else ""
    if gloss_line and (budget is None or used + count_tokens(gloss_line)[0] <= budget):
        used += count_tokens(gloss_line)[0]
    else:
        gloss_line = ""
    out = (header.replace("defs=0/", f"defs={len(kept)}/")
           + "\n".join(kept) + "\n" + stub_line + gloss_line + DECODE)
    rc = receipt(text, out, budget, kept=len(kept), sections=len(sections),
                 gloss=len(anchors), stubs=len(stub_line.splitlines()))
    return out, rc


def main(argv=None):
    argv = argv or sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    args = list(argv)
    text = load_input(args.pop(0))
    budget = None
    query = ""
    glossary = "--no-glossary" not in args
    as_json = "--json-report" in args
    args = [a for a in args if a not in ("--no-glossary", "--json-report")]
    for flag in ("--budget", "--query"):
        if flag in args:
            i = args.index(flag)
            v = args[i + 1]
            args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
            if flag == "--budget":
                budget = int(v)
            else:
                query = v
    out, rc = build(text, budget, query, glossary)
    log_receipt(rc, "minify")
    if as_json:
        print(json.dumps(rc, ensure_ascii=False))
    else:
        print(out)
        print()
        print_receipt(rc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
