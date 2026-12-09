#!/usr/bin/env python3
# selfcheck.py — 检查 token-saver skill 自身体积（SkillReducer 精神：skill 自身也要省token）
# 输出各文件 token 占用，标注常驻(SKILL.md)/按需(references,scripts)，给膨胀预警。
# 用法: selfcheck.py [skill目录，默认脚本所在上级]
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


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    base = argv[0] if argv else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    files = []
    for root, _, fs in os.walk(base):
        for f in sorted(fs):
            if f.endswith(('.md', '.py')):
                files.append(os.path.join(root, f))
    total = 0
    print(f"skill: {base}")
    for fp in files:
        with open(fp, encoding='utf-8') as fh:
            t, m = count_tokens(fh.read())
        total += t
        rel = os.path.relpath(fp, base)
        if rel == 'SKILL.md':
            tag = '常驻'
        elif 'references' in rel or 'scripts' in rel:
            tag = '按需'
        else:
            tag = ''
        flag = '  ⚠超1000' if (rel == 'SKILL.md' and t > 1000) else ''
        print(f"  {rel:42s} {t:5d} ({m}) {tag}{flag}")
    print(f"总计: {total} token")
    print("建议: SKILL.md(常驻)应 < 1000 token；references/scripts 按需加载，不占常驻上下文。")


if __name__ == '__main__':
    main()
