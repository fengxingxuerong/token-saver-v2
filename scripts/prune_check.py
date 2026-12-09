#!/usr/bin/env python3
# prune_check.py — MCP/连接器剪枝清单生成器（M4 机制自动化）
# 输入: 本会话实际保留的连接器（--keep a,b,c 或首个参数逗号分隔）
# 输出: 可关闭的连接器清单 + 每 server ~18k token/轮 回收估算
# 用法: prune_check.py --keep github,feishu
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


# 常见重 token 连接器（每轮注入 tool 定义，按需扩展）
HEAVY = ['agent-mail', 'qq-mail', 'netease-mail', 'tencent-weiyun', 'baidu-netdisk',
         'kdocs', 'feishu', 'dingtalk', 'wecom', 'tencent-docs', 'tencent-map',
         'canva', 'notion', 'github', 'tapd', 'wind-finance', 'westock-mcp', 'cloudbase']
PER_SERVER = 18000  # token/轮 估算（来源：Galarza 实测 18k+）


def main():
    keep = []
    if '--keep' in sys.argv:
        i = sys.argv.index('--keep')
        keep = [x.strip() for x in sys.argv[i + 1].split(',') if x.strip()]
    elif len(sys.argv) > 1:
        keep = [x.strip() for x in sys.argv[1].split(',') if x.strip()]
    closable = [c for c in HEAVY if c not in keep]
    reclaim = len(closable) * PER_SERVER
    kt, km = count_tokens(', '.join(closable))
    print(f"保留: {keep if keep else '(未指定，建议按需评估)'}")
    print(f"可关闭连接器 ({len(closable)}):")
    for c in closable:
        print(f"  - {c}")
    print(f"预估回收: ~{reclaim:,} token/轮 (按每 server {PER_SERVER// 1000}k token/轮估算，{km})")
    print("注: 仅关闭本会话不用的；授权/常用连接器保留。")


if __name__ == '__main__':
    main()
