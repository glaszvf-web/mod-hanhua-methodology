# -*- coding: utf-8 -*-
"""字符集提取器: 从翻译表导出ImGui字形范围(精确集合, 绝不用整块CJK)
用法: python charset_extract.py --tables a.py:EXTRA b.py:T [--extra "：，。"]
输出: 字符数/范围对数/字节数, 并可 --json 打印范围数组。"""
import argparse, importlib.util, json, sys
sys.stdout.reconfigure(encoding="utf-8")

ap = argparse.ArgumentParser()
ap.add_argument("--tables", nargs="+", required=True, help="path:VAR 名单, 后表覆盖前表")
ap.add_argument("--extra", default="", help="额外要覆盖的字符(逐字符)")
ap.add_argument("--json", action="store_true")
A = ap.parse_args()

TABLE = {}
for spec in A.tables:
    path, var = spec.rsplit(":", 1)
    m = importlib.util.module_from_spec(importlib.util.spec_from_file_location(var, path))
    importlib.util.spec_from_file_location(var, path).loader.exec_module(m)
    TABLE.update(getattr(m, var))

codes = set(range(0x20, 0x7F))
for zh in TABLE.values():
    codes.update(ord(c) for c in zh)
codes.update(ord(c) for c in A.extra)
codes = sorted(c for c in codes if c >= 0x20)
pairs = []
for c in codes:
    if pairs and c - pairs[-1][1] <= 2:
        pairs[-1][1] = c
    else:
        pairs.append([c, c])
glyphs = sum(b - a + 1 for a, b in pairs)
print("词条 %d | 非ASCII字符 %d | 范围对 %d | 数组 %d 字节 | 覆盖字形 %d"
      % (len(TABLE), len([c for c in codes if c > 0x7E]), len(pairs), len(pairs) * 4 + 2, glyphs))
if A.json:
    print(json.dumps([v for p in pairs for v in p] + [0]))
