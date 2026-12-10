#!/usr/bin/env python3
# compress_text.py — 文本/文件/JSON 实际压缩（优先真实 token 计数）
# 级别: light(去空行/空白) | strong(去重+竖线索引+删填充词) | extreme(strong+符号代字+截断)
# 选项: --json 走紧凑序列化（去空白/换行，保语义）
import sys, os, re, json

CJK = re.compile(r'[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]')
_ENC = None


def _get_enc():
    global _ENC
    if _ENC is not None:
        return _ENC
    try:
        import tiktoken
        _ENC = tiktoken.get_encoding('cl100k_base')
    except Exception:
        _ENC = False
    return _ENC


def count_tokens(text):
    enc = _get_enc()
    if enc:
        return len(enc.encode(text)), 'real'
    cjk = len(CJK.findall(text))
    non = len(text) - cjk
    return int(cjk * 1.6 + non / 4.0 + 0.5), 'approx'


FILLERS = ['需要注意的是', '值得一提的是', '总的来说', '换言之', '换句话说', '也就是说',
           '具体来说', '实际上', '事实上', '众所周知', '毫无疑问', '显而易见', '综上所述',
           '总而言之', '首先，', '其次，', '最后，', '需要注意的是，', '首先,', '其次,', '最后,']
SYM = {'支持': '✓', '不支持': '✗', '不建议': '✗', '推荐': '✓', '导致': '→', '引起': '→',
       '上升': '↑', '增加': '↑', '下降': '↓', '减少': '↓', '降低': '↓', '错误': '✗',
       '失败': '✗', '成功': '✓', '警告': '⚠', '返回': '→', '调用': '→', '并且': '&',
       '或者': '|', '例如': 'e.g.', '等等': '等', '此外': '+', '然而': '但', '因此': '∴'}
# Longest key first so 不支持 is considered before 支持.
SYM_ORDER = sorted(SYM.items(), key=lambda kv: -len(kv[0]))
# cp936 consoles cannot encode ✓✗→↑↓⚠; printing them raised UnicodeEncodeError.
ASCII_FALLBACK = {'✓': 'OK', '✗': 'NG', '→': '->', '↑': 'up', '↓': 'down', '⚠': '!'}
SYM_ASCII = {k: ASCII_FALLBACK.get(v, v) for k, v in SYM.items()}
_CJK_EDGE = r'[\u4e00-\u9fff]'


def load(arg):
    if os.path.isfile(arg):
        for enc in ('utf-8-sig', 'gbk', 'latin-1'):
            try:
                with open(arg, encoding=enc) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
    return arg


def strip_fillers(ln):
    for f in FILLERS:
        ln = ln.replace(f, '')
    return ln.strip().lstrip('，,、').strip()


def _console_unicode():
    enc = getattr(sys.stdout, 'encoding', None) or 'utf-8'
    try:
        '✓'.encode(enc)
        return True
    except (UnicodeEncodeError, LookupError):
        return False


def symbolize(ln):
    """Never split a compound word.

    Blind test found plain str.replace turned 不支持 into 不✓ and 错误码 into ✗码 —
    both change meaning, and the receipt cannot show it. Only substitute at a
    CJK word boundary, and fall back to ASCII when the console cannot print the
    symbol at all.
    """
    table = SYM if _console_unicode() else SYM_ASCII
    order = sorted(table.items(), key=lambda kv: -len(kv[0]))
    for k, v in order:
        ln = re.sub(r'(?<!' + _CJK_EDGE + r')' + re.escape(k) + r'(?!' + _CJK_EDGE + r')', v, ln)
    return ln


def truncate(ln, n):
    return ln if len(ln) <= n else ln[:n] + '…'


def merge_list_to_pipe(lines):
    out, buf = [], []
    def flush():
        if buf:
            out.append(' | '.join(re.sub(r'^([-\*]|\d+\.)\s+', '', x) for x in buf))
            buf.clear()
    for ln in lines:
        if re.match(r'^([-\*]|\d+\.)\s', ln):
            buf.append(ln)
        else:
            flush()
            out.append(ln)
    flush()
    return out


def compress_text(text, level):
    """Compress prose; never rewrite code.

    Blind test found the old version stripped every line's leading whitespace,
    so compressed Python/YAML lost its structure while still reporting a saving.
    Fenced blocks and indented lines now pass through verbatim; only unindented
    prose is deduped, stripped of fillers, symbolized and truncated.
    """
    out, is_code, fence, seen = [], [], False, set()
    for raw in text.splitlines():
        ln = raw.rstrip()
        if ln.lstrip().startswith('```'):
            fence = not fence
            out.append(ln)
            is_code.append(True)
            continue
        if fence:
            out.append(ln)
            is_code.append(True)
            continue
        if not ln.strip():
            continue
        if ln[:len(ln) - len(ln.lstrip())]:
            out.append(ln)
            is_code.append(True)
            continue
        body = ln.strip()
        if level in ('strong', 'extreme'):
            if body in seen:
                continue
            seen.add(body)
            body = strip_fillers(body)
            if not body:
                continue
        if level == 'extreme':
            body = symbolize(body)
            body = truncate(body, 140)
        out.append(body)
        is_code.append(False)
    if level in ('strong', 'extreme'):
        out = merge_runs(out, is_code)
    return '\n'.join(out)


def merge_runs(lines, is_code):
    """Apply list merging only to prose runs, so code is never joined."""
    out, buf = [], []

    def flush():
        if buf:
            out.extend(merge_list_to_pipe(buf))
            buf.clear()

    for ln, code in zip(lines, is_code):
        if code:
            flush()
            out.append(ln)
        else:
            buf.append(ln)
    flush()
    return out


def compress_json(text):
    obj = json.loads(text)
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'), indent=0)


def safe_stdout():
    """Degrade unencodable characters instead of raising on print()."""
    try:
        sys.stdout.reconfigure(errors='replace')
    except Exception:
        pass


def main():
    safe_stdout()
    if len(sys.argv) < 2:
        print("用法: compress_text.py <文本|文件> [--level strong|extreme] [--json] [--dir <目录>]")
        return
    args = sys.argv[1:]
    level = 'strong'
    as_json = False
    dflag = None
    if '--level' in args:
        i = args.index('--level')
        level = args[i + 1]
        args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
    if '--json' in args:
        as_json = True
        args = [a for a in args if a != '--json']
    if '--dir' in args:
        i = args.index('--dir')
        dflag = args[i + 1]
        args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
    if dflag:
        total0 = total1 = n = 0
        for root, _, fs in os.walk(dflag):
            for f in fs:
                if f.endswith(('.md', '.txt')):
                    fp = os.path.join(root, f)
                    t = load(fp)
                    o = compress_text(t, level)
                    a, _ = count_tokens(t)
                    c, _ = count_tokens(o)
                    total0 += a
                    total1 += c
                    n += 1
                    print(f"  {fp}: {a}->{c} ({(a - c) / a * 100:.1f}%)" if a else f"  {fp}: 0->0")
        if total0:
            print(f"[批量] {n}文件 token {total0}->{total1} 节省{(total0 - total1) / total0 * 100:.1f}%")
        else:
            print("[批量] 未发现 .md/.txt 文件")
        return
    text = load(args[0])
    if as_json:
        try:
            out = compress_json(text)
        except Exception as e:
            print(f"JSON解析失败，回退文本压缩: {e}")
            out = compress_text(text, level)
    else:
        out = compress_text(text, level)
    t0, m0 = count_tokens(text)
    t1, m1 = count_tokens(out)
    pct = (t0 - t1) / t0 * 100 if t0 else 0
    print(f"--{'json' if as_json else level}--")
    print(out)
    print(f"\n[对比] 字符 {len(text)}→{len(out)}  token {t0}({m0})→{t1}({m1})  节省 {pct:.1f}%")


if __name__ == '__main__':
    main()
