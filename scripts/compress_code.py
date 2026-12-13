#!/usr/bin/env python3
# compress_code.py — 代码压缩（对标 Headroom CodeCompressor 轻量版）
# 去注释/空行/尾随空白，折叠连续空行。保语义，不改名、不删代码。
# 注释去除用引号状态机，避免误伤字符串内的 # 与 //。
# 用法: compress_code.py <文件> [--lang py|js|ts|java|go|c]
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


def strip_comments(text, lang):
    out = []
    i, n = 0, len(text)
    in_str = None  # closing delimiter: '"', "'", '"""', "'''", or '`'
    escape = False
    block = False
    prev_sig = ''  # last significant char outside strings/comments (regex heuristic)
    prev_word = ''  # last identifier/keyword seen (return /re/ is a regex)
    str_langs = ('py', 'js', 'ts', 'java', 'go', 'c', 'cpp')
    slash_langs = ('js', 'ts', 'java', 'go', 'c', 'cpp')
    while i < n:
        c = text[i]
        if block:
            if c == '*' and i + 1 < n and text[i + 1] == '/':
                block = False
                i += 2
                continue
            i += 1
            continue
        if in_str:
            if escape:
                out.append(c)
                escape = False
                i += 1
                continue
            # Go raw strings have no escapes; everywhere else \ escapes next char.
            if c == '\\' and not (lang == 'go' and in_str == '`'):
                escape = True
                out.append(c)
                i += 1
                continue
            if text.startswith(in_str, i):
                out.append(in_str)
                i += len(in_str)
                in_str = None
                prev_sig = '"'
                continue
            out.append(c)
            i += 1
            continue
        if lang == 'py' and text.startswith(('"""', "'''"), i):
            in_str = text[i:i + 3]
            out.append(in_str)
            i += 3
            continue
        # JS/TS template literals and Go raw strings: // inside is content.
        if c == '`' and lang in ('js', 'ts', 'go'):
            in_str = '`'
            out.append(c)
            i += 1
            continue
        if c in ('"', "'") and lang in str_langs:
            in_str = c
            out.append(c)
            i += 1
            continue
        if lang == 'py' and c == '#':
            while i < n and text[i] != '\n':
                i += 1
            continue
        if lang in slash_langs and c == '/' and i + 1 < n:
            nxt = text[i + 1]
            if nxt == '/':
                while i < n and text[i] != '\n':
                    i += 1
                continue
            if nxt == '*':
                block = True
                i += 2
                continue
            # JS/TS regex literal: /.../ after an operator/keyword, not after
            # a value (where / is division). Copy verbatim so // inside a
            # pattern like /https?:\/\// is not mistaken for a comment.
            if lang in ('js', 'ts') and nxt != '=' and (
                    prev_sig in '(,=:[!&|?{};+-*%<>^~' or prev_sig == ''
                    or prev_word in ('return', 'typeof', 'case', 'in', 'of',
                                     'new', 'delete', 'void', 'instanceof',
                                     'yield', 'await')):
                j = i + 1
                in_class = False
                while j < n and text[j] != '\n':
                    if text[j] == '\\':
                        j += 2
                        continue
                    if text[j] == '[':
                        in_class = True
                    elif text[j] == ']':
                        in_class = False
                    elif text[j] == '/' and not in_class:
                        break
                    j += 1
                if j < n and text[j] == '/':
                    out.append(text[i:j + 1])
                    i = j + 1
                    prev_sig = '"'
                    continue
        out.append(c)
        if not c.isspace():
            prev_sig = c
            prev_word = prev_word + c if (c.isalnum() or c in '_$') else ''
        i += 1
    return ''.join(out)


def compress_code(text, lang):
    code = strip_comments(text, lang)
    lines = code.splitlines()
    out, blank = [], 0
    for ln in lines:
        s = ln.rstrip()
        if not s:
            blank += 1
            if blank <= 1:
                out.append('')
            continue
        blank = 0
        out.append(s)
    return '\n'.join(out).strip()


def safe_stdout():
    """Degrade unencodable characters instead of raising on print()."""
    try:
        sys.stdout.reconfigure(errors='replace')
    except Exception:
        pass


def main():
    safe_stdout()
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print("用法: compress_code.py <文件> [--lang py|js|ts|java|go|c]")
        return 0
    args = sys.argv[1:]
    lang = 'auto'
    if '--lang' in args:
        i = args.index('--lang')
        if i + 1 >= len(args):
            print("--lang 缺少参数值")
            return 2
        lang = args[i + 1]
        args = [a for j, a in enumerate(args) if j not in (i, i + 1)]
    path = args[0]
    text = None
    for enc in ('utf-8-sig', 'gbk', 'latin-1'):
        try:
            with open(path, encoding=enc) as fh:
                text = fh.read()
            break
        except UnicodeDecodeError:
            continue
        except OSError as exc:
            print(f"无法读取 {path}: {exc.strerror or exc}")
            return 2
    if text is None:
        print(f"无法解码: {path}")
        return 2
    if '\x00' in text:
        print(f"拒绝处理二进制文件: {path}")
        return 2
    if lang == 'auto':
        ext = os.path.splitext(path)[1].lstrip('.')
        lang = {'py': 'py', 'js': 'js', 'ts': 'ts', 'java': 'java',
                'go': 'go', 'c': 'c', 'cpp': 'cpp', 'h': 'c'}.get(ext, 'js')
    out = compress_code(text, lang)
    t0, m0 = count_tokens(text)
    t1, m1 = count_tokens(out)
    pct = (t0 - t1) / t0 * 100 if t0 else 0
    print(f"--lang={lang}--")
    print(out)
    print(f"\n[对比] token {t0}({m0})->{t1}({m1})  节省 {pct:.1f}%  (仅去注释/空白，语义保留)")


if __name__ == '__main__':
    sys.exit(main() or 0)
