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


def symbolize(ln):
    for k, v in SYM.items():
        ln = ln.replace(k, v)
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
    lines = [ln.strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln]
    if level in ('strong', 'extreme'):
        seen, dedup = set(), []
        for ln in lines:
            if ln not in seen:
                seen.add(ln)
                dedup.append(ln)
        lines = dedup
        lines = merge_list_to_pipe(lines)
        lines = [strip_fillers(ln) for ln in lines]
        lines = [ln for ln in lines if ln]
    if level == 'extreme':
        lines = [symbolize(ln) for ln in lines]
        lines = [truncate(ln, 140) for ln in lines]
    return '\n'.join(lines)


def compress_json(text):
    obj = json.loads(text)
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'), indent=0)


def main():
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
