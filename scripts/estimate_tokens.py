#!/usr/bin/env python3
# estimate_tokens.py — token 计数（优先真实 tiktoken cl100k_base，回退字符级近似）
# 用途: 量化任意文本/文件 token 占用，支持压缩前后对比。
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


def load(arg):
    if os.path.isfile(arg):
        for enc in ('utf-8-sig', 'gbk', 'latin-1'):
            try:
                with open(arg, encoding=enc) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
    return arg


def main():
    if len(sys.argv) < 2:
        print("用法: estimate_tokens.py <文本|文件> [<对比文本|文件>]")
        return
    a = load(sys.argv[1])
    ta, ma = count_tokens(a)
    print(f"目标1: 字符={len(a)}  token={ta} ({ma})")
    if len(sys.argv) >= 3:
        b = load(sys.argv[2])
        tb, mb = count_tokens(b)
        diff = ta - tb
        pct = (diff / ta * 100) if ta else 0
        print(f"目标2: 字符={len(b)}  token={tb} ({mb})")
        print(f"节省: {diff} token ({pct:.1f}%)")
    else:
        print("注: real=cl100k_base(tiktoken); approx=字符级估算。环境无tiktoken时自动回退。")
        if ma == "approx" and CJK.search(a):
            print("⚠ approx 对中文重复文本可能高估约 2 倍；对外报数请用 API usage + cost_report.py。")


if __name__ == '__main__':
    main()
