#!/usr/bin/env python3
"""fit.py — query-aware budgeted context fitting (LLMLingua / tokenfold idea, no model call).

Usage:
  fit.py <text|file> [--budget N|+N|*F] [--query Q] [--ratio 0.6]
        [--level light|strong|extreme] [--keep-regex REGEX]
        [--json-report] [--strict]

Hard budget + receipt; dropped chunks contribute their anchor lines as stubs.
"""
import sys
import os
import re
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tokencore import (  # noqa: E402
    load_input, split_chunks, split_oversized, quality_score, count_tokens, receipt,
    print_receipt, term_set, is_anchor_line, overlap_score, safe_stdout, log_receipt,
)

SYM = {
    "支持": "✓", "不支持": "✗", "不建议": "✗", "推荐": "✓", "导致": "→", "引起": "→",
    "上升": "↑", "增加": "↑", "下降": "↓", "减少": "↓", "降低": "↓", "错误": "✗",
    "失败": "✗", "成功": "✓", "警告": "⚠", "并且": "&", "或者": "|", "此外": "+",
    "然而": "但", "因此": "∴",
}
# Longest first so 不支持/不建议 win over 支持.
SYM_ORDER = sorted(SYM.items(), key=lambda kv: -len(kv[0]))
_CJK_EDGE = r"[\u4e00-\u9fff]"


def sym_lines(lines):
    """Symbol substitution that never splits a compound word.

    Plain str.replace turns 错误码 into ✗码 and, because 支持 is tried before
    不支持, turns 不支持 into 不✓ — both change the meaning.
    """
    for k, v in SYM_ORDER:
        pat = re.compile(r"(?<!" + _CJK_EDGE + r")" + re.escape(k) + r"(?!" + _CJK_EDGE + r")")
        lines = [pat.sub(v, ln) for ln in lines]
    return lines
FILLERS = ("需要注意的是", "值得一提的是", "总的来说", "换句话说", "也就是说",
           "具体来说", "实际上", "事实上", "众所周知", "综上所述", "首先，", "其次，", "最后，")


def parse_budget(expr, text):
    """LLMLingua-style budget expression: +100, -50, *0.5, /2, or plain int."""
    expr = str(expr).strip()
    m = re.match(r"^([+\-*/])\s*(\d+(?:\.\d+)?)$", expr)
    if not m:
        return int(expr)
    base = count_tokens(text)[0]
    op, num = m.group(1), float(m.group(2))
    if op == "+":
        val = base + num
    elif op == "-":
        val = base - num
    elif op == "*":
        val = base * num
    else:
        val = base / num if num else base
    return max(1, int(val))


def clean_lines(text, level):
    """Compress prose without rewriting code.

    Blind test found: stripping every line's leading whitespace turned
    `def f():` plus its indented body into flat lines, so the compressed Python
    no longer parsed — while the receipt still reported a saving. Indentation is
    semantics in Python/YAML and structure in Markdown lists, so it survives:
    fenced blocks and indented lines are passed through verbatim, only
    unindented prose is deduped, trimmed of fillers and symbolized.
    """
    out, fence, seen = [], False, set()
    for raw in text.splitlines():
        ln = raw.rstrip()
        if ln.lstrip().startswith("```"):
            fence = not fence
            out.append(ln)
            continue
        if fence:
            out.append(ln)
            continue
        if not ln.strip():
            continue
        indent = ln[:len(ln) - len(ln.lstrip())]
        if indent:
            out.append(ln)
            continue
        body = ln.strip()
        if level in ("strong", "extreme"):
            if body in seen:
                continue
            seen.add(body)
            for f in FILLERS:
                body = body.replace(f, "")
            body = body.lstrip("，,、").strip()
            if not body:
                continue
        if level == "extreme":
            body = sym_lines([body])[0]
            if len(body) > 140:
                body = body[:140] + "…"
        out.append(body)
    return "\n".join(out)


def extract_lines(chunk, terms, ctx=1):
    """Line-level extraction: keep query hits, anchors and headings, plus ctx neighbours.

    Chunk-level selection keeps every line of a kept chunk, so a query that points
    at one line still pays for the whole block. This narrows that without dropping
    anchors or the immediate context a fact needs to stay readable.
    """
    lines = chunk.splitlines()
    keep = set()
    for i, ln in enumerate(lines):
        if (term_set(ln) & terms) or is_anchor_line(ln) or ln.strip().startswith("#"):
            for j in range(max(0, i - ctx), min(len(lines), i + ctx + 1)):
                keep.add(j)
    if not keep or len(keep) == len(lines):
        return chunk
    out, prev = [], -2
    for i in sorted(keep):
        if i > prev + 1 and out:
            out.append("…")
        out.append(lines[i])
        prev = i
    return "\n".join(out)


def _hard_truncate(text, budget):
    """Longest character prefix that fits the budget (binary search)."""
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if count_tokens(text[:mid])[0] <= budget:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo]


def build_output(text, budget=None, query="", ratio=1.0, level="strong",
                 keep_re=None, max_anchor_stubs=4, min_overlap=0.0, line_ctx=None,
                 stub_ratio=0.0):
    chunks = split_chunks(text)
    if not chunks:
        chunks = [text]
    # A chunk bigger than the whole budget can only be kept whole or dropped
    # whole, so a 1152-token document under a 600 budget degenerated into one
    # truncated blob. Re-split relative to the budget, not a fixed threshold.
    if budget:
        floor = max(50, budget // 2)
        expanded = []
        for c in chunks:
            if count_tokens(c)[0] > budget:
                expanded.extend(split_oversized(c, max_tokens=floor))
            else:
                expanded.append(c)
        chunks = expanded
    terms = term_set(query)

    def prep(i):
        c = chunks[i]
        if line_ctx is not None and terms:
            c = extract_lines(c, terms, line_ctx)
        return clean_lines(c, level)

    scored = sorted(
        ((quality_score(c, terms, keep_re), i) for i, c in enumerate(chunks)),
        key=lambda x: (-x[0], x[1]),
    )
    if budget is None:
        n = max(1, int(len(chunks) * ratio)) if ratio < 1 else len(chunks)
        keep_idx = [i for _, i in scored[:n]]
    else:
        header = "[fit]\n"
        ranked = [i for _, i in scored]
        keep_idx, used = [], count_tokens(header)[0]
        sep_cost = count_tokens("\n\n")[0]
        for i in ranked:
            tc = count_tokens(prep(i))[0]
            sep = sep_cost if keep_idx else 0
            if used + sep + tc > budget:
                continue
            # The budget is a ceiling, not a target. Once something is kept, a chunk
            # that shares no query terms adds context but no answer, so drop it.
            if min_overlap and terms and keep_idx and overlap_score(chunks[i], terms) <= min_overlap:
                continue
            keep_idx.append(i)
            used += sep + tc
        def assemble(idx, stub_list):
            body = "\n\n".join(prep(i) for i in sorted(idx))
            tail = ("\n[anchors]\n" + "\n".join(stub_list)) if stub_list else ""
            # The marker tells a reader that context was elided. When nothing was
            # elided it is pure overhead, so do not charge the user for it.
            head = header if len(idx) < len(chunks) else ""
            return head + body + tail

        # No chunk fits whole (one huge unbreakable line, or a budget below every
        # chunk). Returning an empty body is useless, so truncate the best chunk.
        if not keep_idx:
            tail = "\n…[truncated]"
            avail = budget - count_tokens(header)[0] - count_tokens(tail)[0]
            if avail > 20:
                body = _hard_truncate(prep(ranked[0]), avail) + tail
                return header + body, 1, len(chunks) - 1

        # Anchor stubs preserve anchor lines from dropped chunks. Measured cost:
        # 46% of the output by default and 71% with min_overlap, while changing no
        # recall in any tested scenario (20-case benchmark, 40 anchor facts, 12
        # prose facts, poor-query and no-query cases). So cap them at a fraction
        # of the body rather than a fixed line count.
        stubs = []
        if max_anchor_stubs and stub_ratio:
            stub_budget = int(count_tokens(assemble(keep_idx, []))[0] * stub_ratio)
            stub_used = 0
            for i in ranked:
                if i in keep_idx:
                    continue
                for ln in chunks[i].splitlines():
                    s = ln.strip()
                    if not is_anchor_line(ln) or len(s) > 160 or s in stubs:
                        continue
                    cost = count_tokens(s)[0] + 1
                    if len(stubs) >= max_anchor_stubs or stub_used + cost > stub_budget:
                        continue
                    stubs.append(s)
                    stub_used += cost
                if len(stubs) >= max_anchor_stubs:
                    break

        # Enforce the hard budget on the assembled string, not on per-chunk estimates.
        # Stubs go first: they showed no recall benefit in any tested scenario, so
        # dropping body content to make room for them is the wrong trade.
        while count_tokens(assemble(keep_idx, stubs))[0] > budget:
            if stubs:
                stubs.pop()
            elif keep_idx:
                keep_idx.pop()
            else:
                break
        out = assemble(keep_idx, stubs)
        return out, len(keep_idx), len(chunks) - len(keep_idx)

    keep_idx.sort()
    body = "\n\n".join(prep(i) for i in keep_idx)
    # A tool that saves tokens must not add them: on a small input the status
    # header cost more than the body saved. Emit it only when it carries news
    # (something was dropped, or a ratio/budget was applied).
    header = ""
    if keep_idx and len(keep_idx) != len(chunks):
        header = f"[fit] kept {len(keep_idx)}/{len(chunks)} | ratio={ratio} | q={query or '-'}\n\n"
    out = header + body
    return out, len(keep_idx), len(chunks) - len(keep_idx)


def main(argv=None):
    argv = argv or sys.argv[1:]
    safe_stdout()
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    args = list(argv)
    text = load_input(args.pop(0))
    budget = None
    query = ""
    ratio = 1.0
    level = "strong"
    keep_re = None
    min_overlap = 0.0
    line_ctx = None
    as_json = "--json-report" in args
    strict = "--strict" in args
    args = [a for a in args if a not in ("--json-report", "--strict")]
    for flag in ("--budget", "--query", "--ratio", "--level", "--keep-regex",
                 "--min-overlap", "--line-ctx"):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args):
                print(f"{flag} 缺少参数值\n\n{__doc__.strip()}")
                return 2
            val = args[i + 1]
            args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
            if flag == "--budget":
                try:
                    budget = parse_budget(val, text)
                except (TypeError, ValueError):
                    print(f"--budget 需要整数或 +N/-N/*F，收到: {val!r}")
                    return 2
            elif flag == "--query":
                query = val
            elif flag == "--ratio":
                try:
                    ratio = float(val)
                except ValueError:
                    print(f"--ratio 需要小数，收到: {val!r}")
                    return 2
            elif flag == "--level":
                level = val
            elif flag == "--keep-regex":
                keep_re = val
            elif flag == "--min-overlap":
                min_overlap = float(val)
            elif flag == "--line-ctx":
                line_ctx = int(val)
    out, kept, dropped = build_output(text, budget, query, ratio, level, keep_re,
                                      min_overlap=min_overlap, line_ctx=line_ctx)
    rc = receipt(text, out, budget, kept=kept, dropped=dropped, query=query or None)
    log_receipt(rc, "fit")
    if as_json:
        print(json.dumps(rc, ensure_ascii=False))
    else:
        print(out)
        print()
        print_receipt(rc)
    return 2 if (strict and budget is not None and not rc["budget_met"]) else 0


if __name__ == "__main__":
    sys.exit(main())
