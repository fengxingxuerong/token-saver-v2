#!/usr/bin/env python3
"""tokencore.py — token-saver v2 shared utilities (stdlib only; tiktoken optional).

Borrowed ideas:
  - openai/tiktoken (MIT): real BPE token count when available.
  - microsoft/LongLLMLingua (MIT): query-aware relevance scoring.
  - ojuschugh1/sqz (Apache-2.0): anchors that an agent can act on are kept.
Never import third-party code at module import time.
"""
import os
import re
import sys
import json
from datetime import datetime

_ENC = None
_ENC_TRIED = False
CJK = re.compile(r"[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]")
# Every quantifier is bounded: unbounded [\w...]+\. and [A-Za-z0-9_]*- backtrack
# quadratically on long CJK prose (\w matches CJK) and long ASCII tokens
# (base64 blobs) — a 400k-char single line effectively hung fit.py.
ANCHOR_RE = re.compile(
    r"(https?://\S{1,1000}"
    r"|\b\d{4}-\d{2}-\d{2}\b"
    r"|\b[A-Za-z][A-Za-z0-9_]{0,100}(?:-[A-Za-z0-9_]{1,100})+\b"
    r"|/[A-Za-z0-9_][A-Za-z0-9_./-]{0,500}"
    r"|(?:[A-Za-z0-9_./\\-]{1,200}|[\w./\\-]{1,16})\.[A-Za-z0-9]{1,6}(?::\d+)?"
    r"|\b\d+(?:\.\d+)?[a-zA-Z%]{0,3}\b"
    r"|\b[A-Z][A-Z0-9_]{2,}\b"
    r"|`[^`]{1,500}`)"
)
FILLERS = (
    "需要注意的是", "值得一提的是", "总的来说", "换句话说", "也就是说", "具体来说",
    "实际上", "事实上", "众所周知", "毫无疑问", "显而易见", "综上所述", "总而言之",
    "首先，", "其次，", "最后，", "in order to", "it is worth noting that",
    "as we all know", "generally speaking",
)


def get_enc():
    global _ENC, _ENC_TRIED
    if _ENC_TRIED:
        return _ENC
    _ENC_TRIED = True
    try:
        import tiktoken
        _ENC = tiktoken.get_encoding("cl100k_base")
    except Exception:
        _ENC = None
    return _ENC


def count_tokens(text):
    """Return (tokens, 'real'|'approx')."""
    enc = get_enc()
    if enc is not None:
        try:
            return len(enc.encode(text)), "real"
        except Exception:
            pass
    cjk = len(CJK.findall(text))
    non = len(text) - cjk
    return int(cjk * 1.6 + non / 4.0 + 0.5), "approx"


def can_encode(text, stream=None):
    """True if the target console can render text.

    Windows cmd.exe defaults to cp936, which has no ✓✗→↑↓⚠. Printing a receipt
    with those characters raised UnicodeEncodeError and killed the run after all
    the work was already done.
    """
    enc = getattr(stream or sys.stdout, "encoding", None) or "utf-8"
    try:
        text.encode(enc)
        return True
    except (UnicodeEncodeError, LookupError):
        return False


def safe_stdout():
    """Degrade unencodable characters instead of raising on print()."""
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass


def read_text_file(path):
    """Read a text file with encoding fallback for Chinese Windows.

    Blind test found: a GBK-encoded Chinese file raised UnicodeDecodeError,
    and load_input silently fell back to returning the PATH STRING as if it
    were content — compression then operated on the filename. Never do that.
    utf-8-sig strips BOM; gbk covers legacy Chinese Windows; latin-1 is a
    guaranteed last resort so a real file is never treated as literal text.
    """
    last = None
    for enc in ("utf-8-sig", "gbk", "latin-1"):
        try:
            with open(path, encoding=enc) as f:
                return f.read()
        except (UnicodeDecodeError, LookupError) as exc:
            last = exc
        except OSError as exc:
            raise  # real I/O errors must surface
    raise last if last else OSError(path)


def load_input(arg):
    """Read file if path exists, otherwise treat arg as literal text."""
    if isinstance(arg, str) and os.path.isfile(arg):
        return read_text_file(arg)
    return arg


def term_set(text):
    """Query terms: ASCII words, CJK bigrams, anchors. Case-insensitive."""
    if not text:
        return set()
    low = text.lower()
    terms = set(re.findall(r"[a-z0-9_]{2,}", low))
    cjk = "".join(CJK.findall(low))
    terms.update(cjk[i:i + 2] for i in range(len(cjk) - 1))
    terms.update(a.lower() for a in ANCHOR_RE.findall(text))
    return terms


def overlap_score(text, query_terms):
    if not query_terms:
        return 0.0
    ts = term_set(text)
    if not ts:
        return 0.0
    return len(ts & query_terms) / max(1, len(query_terms))


MAX_CHUNK_TOKENS = 1200
_SENT_END = re.compile(r"(?<=[。！？!?；;])")


def _split_blank(text):
    """Split on blank lines; keep fenced code blocks atomic."""
    lines = text.splitlines()
    chunks, buf, fence = [], [], False
    for ln in lines:
        if ln.lstrip().startswith("```"):
            fence = not fence
            buf.append(ln)
            continue
        if not fence and not ln.strip():
            if buf:
                chunks.append("\n".join(buf))
                buf = []
        else:
            buf.append(ln)
    if buf:
        chunks.append("\n".join(buf))
    return chunks


def _hard_slice(text, max_tokens):
    """Slice an unbreakable run (no sentence punctuation) into fitting pieces.

    Worst-case approx cost is 1.6 tokens/CJK char, so max_tokens*3//5 chars
    stays under budget; ASCII pieces are smaller than strictly needed, which
    only affects pathological punctuation-free lines.
    """
    step = max(50, max_tokens * 3 // 5)
    return [text[i:i + step] for i in range(0, len(text), step)]


def _split_sentences(text, max_tokens):
    """Pack sentences up to max_tokens; keeps the terminal punctuation."""
    parts = []
    for p in _SENT_END.split(text):
        if not p.strip():
            continue
        if count_tokens(p)[0] > max_tokens:
            parts.extend(_hard_slice(p, max_tokens))
        else:
            parts.append(p)
    out, buf, used = [], [], 0
    for p in parts:
        t = count_tokens(p)[0]
        if buf and used + t > max_tokens:
            out.append("".join(buf))
            buf, used = [], 0
        buf.append(p)
        used += t
    if buf:
        out.append("".join(buf))
    return out


def split_oversized(chunk, max_tokens=MAX_CHUNK_TOKENS):
    """Re-split a chunk too big to be useful.

    Blind test found: Chinese Word/PDF exports often carry no blank line between
    paragraphs, so a 6509-token document became ONE chunk and budget fitting
    degraded to all-or-nothing — the tool could only keep everything or drop
    everything. Split on headings first (a section stays together), then on
    lines, then on sentence ends. Fenced code stays atomic.
    """
    pieces, buf, fence = [], [], False
    for ln in chunk.splitlines():
        if ln.lstrip().startswith("```"):
            fence = not fence
            buf.append(ln)
            continue
        if not fence and re.match(r"^#{1,6}\s", ln) and buf:
            pieces.append("\n".join(buf))
            buf = []
        buf.append(ln)
    if buf:
        pieces.append("\n".join(buf))

    out = []
    for p in pieces:
        if count_tokens(p)[0] <= max_tokens:
            out.append(p)
            continue
        lines = [l for l in p.splitlines() if l.strip()]
        if len(lines) > 1:
            for ln in lines:
                if count_tokens(ln)[0] > max_tokens:
                    out.extend(_split_sentences(ln, max_tokens))
                else:
                    out.append(ln)
        else:
            out.extend(_split_sentences(p, max_tokens))
    return out


def split_chunks(text):
    """Split on blank lines, then re-split any chunk too large to fit a budget."""
    out = []
    for c in _split_blank(text):
        if count_tokens(c)[0] > MAX_CHUNK_TOKENS:
            out.extend(split_oversized(c))
        else:
            out.append(c)
    return out


def is_anchor_line(line):
    s = line.strip()
    return (
        s.startswith("#") or s.startswith("```") or
        bool(ANCHOR_RE.search(s)) or bool(re.match(r"^([-*]|\d+\.)\s", s))
    )


def quality_score(chunk, query_terms=None, keep_re=None):
    """Higher = more worth keeping. Deterministic, no model call.

    Structure is scored as density and capped, so one anchor-dense chunk cannot
    outrank everything else; when a query is supplied, query relevance dominates.
    """
    if not chunk.strip():
        return -999.0
    lines = [l for l in chunk.splitlines() if l.strip()]
    nlines = max(1, len(lines))
    anchors = sum(1 for l in lines if is_anchor_line(l))
    filler = sum(chunk.count(f) for f in FILLERS)
    heads = sum(1 for l in lines if l.strip().startswith("#"))
    length = min(len(chunk), 1200)
    anchor_density = min(1.0, anchors / nlines)
    head_density = min(1.0, heads / nlines)
    score = (1.0 + 3.0 * anchor_density + 1.5 * head_density
             - 1.8 * filler + length / 900.0)
    if query_terms:
        score += 12.0 * overlap_score(chunk, query_terms)
    if keep_re:
        try:
            if re.search(keep_re, chunk):
                score += 12.0
        except re.error:
            pass
    return score


def receipt(original, final, budget=None, **extra):
    t0, m0 = count_tokens(original)
    t1, m1 = count_tokens(final)
    out = {
        "original_tokens": t0,
        "final_tokens": t1,
        "saved_tokens": t0 - t1,
        "saving_pct": round((t0 - t1) / t0 * 100, 1) if t0 else 0.0,
        "mode": m0 if m0 == m1 else f"{m0}->{m1}",
        "scope": "prompt-only",
    }
    if budget is not None:
        out["budget"] = budget
        out["budget_met"] = t1 <= budget
    out.update(extra)
    return out


def ledger_path():
    """Where the savings ledger lives. Overridable for tests and for users who
    keep config elsewhere."""
    p = os.environ.get("TOKEN_SAVER_LEDGER")
    if p:
        return p
    return os.path.join(os.path.expanduser("~"), ".token-saver", "ledger.jsonl")


def log_receipt(rc, tool="fit", path=None):
    """Append one ledger row — counts only, never the text that was compressed.

    A single receipt scrolls away, so without a record the user cannot tell
    whether the skill does anything over a week. This is the difference between
    "it seems shorter" and "it saved 77k tokens this month".

    Logging must never break a compression: every failure is swallowed.
    """
    if path is None and os.environ.get("TOKEN_SAVER_NO_LOG"):
        return
    try:
        dest = path or ledger_path()
        parent = os.path.dirname(dest)
        if parent:
            os.makedirs(parent, exist_ok=True)
        row = {
            "ts": datetime.now().isoformat(timespec="seconds"),
            "tool": tool,
            "orig": rc.get("original_tokens"),
            "final": rc.get("final_tokens"),
            "saved": rc.get("saved_tokens"),
            "pct": rc.get("saving_pct"),
            "mode": rc.get("mode"),
        }
        with open(dest, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    except (OSError, TypeError, ValueError):
        pass


def print_receipt(rc, stream=None):
    stream = stream or __import__("sys").stdout
    bits = [
        f"tokens {rc['original_tokens']}->{rc['final_tokens']} ({rc['mode']})",
    ]
    # Reporting a negative saving as "省 -76%" reads as a saving. Say growth.
    if rc["saving_pct"] < 0:
        bits.append(f"增 {abs(rc['saving_pct'])}%")
    else:
        bits.append(f"省 {rc['saving_pct']}%")
    if "budget" in rc:
        bits.append(f"预算 {rc['budget']} {'OK' if rc['budget_met'] else '未达标'}")
    for k in ("kept", "dropped", "reused", "ref_token_cost", "prefix_tokens", "dynamic_tokens"):
        if k in rc:
            bits.append(f"{k}={rc[k]}")
    print("[receipt] " + " | ".join(bits), file=stream)


def longest_common_prefix(strings):
    if not strings:
        return ""
    # Line-level first: cache prefixes are most stable at line boundaries.
    a = strings[0].splitlines()
    for s in strings[1:]:
        b = s.splitlines()
        n = 0
        while n < min(len(a), len(b)) and a[n] == b[n]:
            n += 1
        a = a[:n]
        if not a:
            break
    line_level = "\n".join(a)
    if line_level:
        return line_level
    # Fallback: single-line prompts differing only in a trailing number/param
    # share most characters. A line-level comparison misses all of them, so
    # fall back to character-level LCP (common for real cache reuse).
    base = strings[0]
    n = 0
    for s in strings[1:]:
        m = 0
        while m < min(len(base), len(s)) and base[m] == s[m]:
            m += 1
        n = m if n == 0 else min(n, m)
        if n == 0:
            break
    return base[:n]


def usage_summary(raw):
    """Normalize a provider API response / usage dict into a cost ledger row.

    Accepts either {'usage': {...}} or the usage dict itself. Cost is kept in
    the provider's original unit/currency; no conversion is attempted.
    """
    if not isinstance(raw, dict):
        return {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0,
                "reasoning_tokens": 0, "cached_tokens": 0, "created_cache_tokens": 0,
                "cost": None, "cost_source": None}
    u = raw.get("usage", raw)
    if not isinstance(u, dict):
        u = {}
    p = u.get("prompt_tokens", 0) or 0
    c = u.get("completion_tokens", 0) or 0
    total = u.get("total_tokens", p + c) or 0
    pd = u.get("prompt_tokens_details", {}) or {}
    cd = u.get("completion_tokens_details", {}) or {}
    cost = u.get("cost")
    source = "usage.cost" if cost is not None else None
    if cost is None:
        details = u.get("cost_details", {}) or {}
        cost = details.get("total_cost")
        if cost is not None:
            source = "usage.cost_details.total_cost"
    if cost is None:
        details = u.get("cost_details", {}) or {}
        cost = details.get("upstream_inference_cost")
        if cost is not None:
            source = "usage.cost_details.upstream_inference_cost"
    try:
        cost = float(cost) if cost is not None else None
    except (TypeError, ValueError):
        cost = None
        source = None
    return {
        "prompt_tokens": p,
        "completion_tokens": c,
        "total_tokens": total,
        "reasoning_tokens": cd.get("reasoning_tokens", 0) or 0,
        "cached_tokens": pd.get("cached_tokens", 0) or 0,
        "created_cache_tokens": (pd.get("created_cache_tokens")
                                 or pd.get("cache_write_tokens") or 0),
        "cost": cost,
        "cost_source": source,
    }


def compare_usage(before_raw, after_raw):
    """Compare two real API usages. Verdict prefers cost, then total tokens."""
    b = usage_summary(before_raw)
    a = usage_summary(after_raw)
    def diff(k):
        return round(a[k] - b[k], 6)
    prompt_saved = b["prompt_tokens"] - a["prompt_tokens"]
    total_saved = b["total_tokens"] - a["total_tokens"]
    cost_saved = (b["cost"] - a["cost"]
                  if b["cost"] is not None and a["cost"] is not None else None)
    if cost_saved is not None:
        verdict = "省钱" if cost_saved > 0 else ("更贵" if cost_saved < 0 else "持平")
        basis = "provider cost"
    elif b["total_tokens"] and a["total_tokens"]:
        verdict = "省 token" if total_saved > 0 else ("更贵" if total_saved < 0 else "持平")
        basis = "total_tokens (no cost field)"
    else:
        verdict = "数据不足"
        basis = "missing usage fields"
    return {
        "verdict": verdict,
        "basis": basis,
        "before": b,
        "after": a,
        "prompt_saved": prompt_saved,
        "prompt_saving_pct": round(prompt_saved / b["prompt_tokens"] * 100, 1)
        if b["prompt_tokens"] else 0.0,
        "total_saved": total_saved,
        "reasoning_delta": diff("reasoning_tokens"),
        "completion_delta": diff("completion_tokens"),
        "cost_saved": cost_saved,
        "cost_saving_pct": round(cost_saved / b["cost"] * 100, 1)
        if cost_saved is not None and b["cost"] else None,
        "note": "成本单位/币种按供应商原样，不做换算；prompt 节省不等于总成本节省。",
    }


def to_json(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2)
