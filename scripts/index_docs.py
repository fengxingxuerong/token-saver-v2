#!/usr/bin/env python3
# index_docs.py — 目录/文档 → 竖线索引（对标 prompt-compression 核心技巧，自动化落地）
# 用途: 把目录结构或文档提纲压成 `|` 分隔紧凑索引，便于被动加载+按需定位，省 70-80% token。
# 用法: index_docs.py <目录|文件>
import sys, os, re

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


def collect(path, out):
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for f in sorted(files):
            if f.startswith('.'):
                continue
            out.append(os.path.relpath(os.path.join(root, f), path))


def index_dir(path):
    try:
        entries = sorted(os.listdir(path))
    except Exception:
        return ''
    files, dirs = [], []
    for e in entries:
        if e.startswith('.'):
            continue
        (dirs if os.path.isdir(os.path.join(path, e)) else files).append(e)
    parts = []
    if files:
        parts.append('{' + ','.join(files) + '}')
    for d in dirs:
        sub = index_dir(os.path.join(path, d))
        parts.append(f'{d}:{sub}' if sub else d)
    return '|'.join(parts)


def index_file(path):
    text = None
    for enc in ('utf-8-sig', 'gbk', 'latin-1'):
        try:
            with open(path, encoding=enc) as f:
                text = f.read()
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise OSError("cannot decode: " + path)
    lines = text.splitlines()
    items = []
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        m = re.match(r'^#+\s+(.*)', s)
        if m:
            items.append(m.group(1))
            continue
        if re.match(r'^([-\*]|\d+\.)\s', s):
            items.append(re.sub(r'^([-\*]|\d+\.)\s+', '', s))
    return ' | '.join(items)


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print("用法: index_docs.py <目录|文件>")
        return 0
    target = sys.argv[1]
    if not os.path.exists(target):
        print(f"不存在: {target}")
        return 2
    if os.path.isdir(target):
        idx = index_dir(target)
        flat = []
        collect(target, flat)
        flat_txt = '\n'.join(flat)
        tf, mf = count_tokens(flat_txt)
        ti, mi = count_tokens(idx)
        pct = (tf - ti) / tf * 100 if tf else 0
        print(idx)
        print(f"\n[对比] 扁平列表 {tf}({mf})→索引 {ti}({mi}) token  节省 {pct:.1f}%")
    else:
        idx = index_file(target)
        print(idx)
        print(f"\n[索引] token≈{count_tokens(idx)[0]}({count_tokens(idx)[1]})")


if __name__ == '__main__':
    sys.exit(main() or 0)
