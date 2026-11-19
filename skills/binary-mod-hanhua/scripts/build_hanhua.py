# -*- coding: utf-8 -*-
"""二进制mod汉化·通用构建器（地铁RNG系 winmm.dll 实战验证版）
用法: python build_hanhua.py --config cfg_ll.py

流水线(全部继承自实战验证的 build_v5/build_ll):
  1) 翻译表合并(后表覆盖前表) -> 等长NUL填充替换(边界校验+保护带)
  2) 偏移override(贴着二进制数据的串)
  3) 字体文件名块精确重写(按指针实际读取偏移, r13/r12)
  4) 精确字符集提取 -> 新增PE只读节 .cnrng 存放范围数组
  5) patch点 jmp stub -> stub lea数组 -> 写回 [rsp+0x28] (GlyphRanges参数)
配置文件字段见 cfg_ll.py / cfg_2033.py 示例。"""
import argparse, importlib.util, struct, hashlib, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

ap = argparse.ArgumentParser()
ap.add_argument("--config", required=True)
A = ap.parse_args()
spec = importlib.util.spec_from_file_location("cfg", A.config)
cfg = importlib.util.module_from_spec(spec); spec.loader.exec_module(cfg)

for k in ("SRC", "DST", "TABLES", "R13_OFF", "R12_OFF", "PATCH_RVA", "STUB_RVA"):
    assert hasattr(cfg, k), "配置缺字段 " + k
FONT_NEW = getattr(cfg, "FONT_NEW", "simhei.ttf")
OVERRIDES = getattr(cfg, "OVERRIDES", [])
PROTECT = list(getattr(cfg, "PROTECT", []))

data = Path(cfg.SRC).read_bytes()
out = bytearray(data)

# PROTECT 自动模式: ResolutionFix INI键簇 ±0x120 + 固定两点
ini = data.find(b"ResolutionFix")
assert ini != -1, "未找到INI键簇"
PROTECT = [(ini - 0x120, ini + 0x120), (cfg.STUB_RVA, cfg.STUB_RVA + 0x68), (cfg.PATCH_RVA, cfg.PATCH_RVA + 9)] + PROTECT
def protected(o, ln):
    return any(o < e and o + ln > s for s, e in PROTECT)

# ---- 1) 翻译表合并 + 等长替换 ----
TABLE = {}
for t in cfg.TABLES:
    path, var = t.rsplit(":", 1)
    m = importlib.util.module_from_spec(importlib.util.spec_from_file_location(var, path))
    importlib.util.spec_from_file_location(var, path).loader.exec_module(m)
    TABLE.update(getattr(m, var))

replaced = 0
too_long, not_found = [], []
for en, zh in TABLE.items():
    enb = en.encode("ascii"); zhb = zh.encode("utf-8")
    if len(zhb) > len(enb):
        too_long.append(en); continue
    idx, hits = 0, 0
    while True:
        i = data.find(enb, idx)
        if i == -1: break
        idx = i + len(enb)
        pre = data[i-1] if i else 0
        if not (pre == 0 or pre < 0x20 or pre > 0x7E): continue
        if i + len(enb) >= len(data) or data[i + len(enb)] != 0: continue
        if protected(i, len(enb)): continue
        out[i:i+len(enb)] = zhb + b"\x00" * (len(enb) - len(zhb))
        hits += 1
    if hits: replaced += hits
    else: not_found.append(en)

# ---- 2) 偏移override ----
for off, en, zh in OVERRIDES:
    enb = en.encode("ascii"); zhb = zh.encode("utf-8")
    assert bytes(out[off:off+len(enb)]) == enb, "override偏移内容不符: %X" % off
    assert len(zhb) <= len(enb)
    out[off:off+len(enb)] = zhb + b"\x00" * (len(enb) - len(zhb))
    replaced += 1

# ---- 3) 字体文件名块精确重写 ----
F16 = lambda s: s.encode("utf-16-le")
name = F16(FONT_NEW) + b"\x00\x00"
assert len(name) <= 24 and len(name) % 2 == 0
o_r13, o_r12 = cfg.R13_OFF, cfg.R12_OFF
def utf16_at(buf, off):
    cs = []
    while True:
        cp = buf[off] | (buf[off+1] << 8)
        if cp == 0: return "".join(cs)
        cs.append(chr(cp)); off += 2
s13, s12 = utf16_at(out, o_r13), utf16_at(out, o_r12)
print("字体指针原串: r13=%r r12=%r" % (s13, s12))
assert "segoeui" in s13.lower() and "segoeui" in s12.lower(), "字体名块原串不符, 中止"
pad13 = (len(F16(s13)) + 2) - len(name)          # 原串槽位剩余
out[o_r13:o_r13+len(name)] = name
if pad13 > 0:
    out[o_r13+len(name):o_r13+len(name)+pad13] = b"\x00" * pad13
out[o_r13-2:o_r13] = b"\x00\x00"
slot12 = len(F16(s12)) + 2
out[o_r12:o_r12+len(name)] = name
if slot12 > len(name):
    out[o_r12+len(name):o_r12+slot12] = b"\x00" * (slot12 - len(name))

# ---- 4) 精确字符集 + 新增PE节 ----
codes = set(range(0x20, 0x7F))
for zh in TABLE.values():
    codes.update(ord(c) for c in zh)
for _, _, zh in OVERRIDES:
    codes.update(ord(c) for c in zh)
codes = sorted(c for c in codes if c >= 0x20)
pairs = []
for c in codes:
    if pairs and c - pairs[-1][1] <= 2:
        pairs[-1][1] = c
    else:
        pairs.append([c, c])
flat = [v for p in pairs for v in p] + [0]
arr = b"".join(struct.pack("<H", v) for v in flat)

e_lfanew = struct.unpack_from("<I", out, 0x3C)[0]
nsec     = struct.unpack_from("<H", out, e_lfanew + 6)[0]
size_opt = struct.unpack_from("<H", out, e_lfanew + 4 + 16)[0]
opt_off  = e_lfanew + 4 + 20
filealign = struct.unpack_from("<I", out, opt_off + 36)[0]
secalign  = struct.unpack_from("<I", out, opt_off + 32)[0]
sec_table = opt_off + size_opt
secs = [struct.unpack_from("<IIII", out, sec_table + i * 40 + 8) for i in range(nsec)]
first_raw = min(pr for _, _, _, pr in secs if pr > 0)
assert sec_table + (nsec + 1) * 40 <= first_raw, "节表空间不足"
new_va = max(va + vs for vs, va, _, _ in secs)
new_va = (new_va + secalign - 1) & ~(secalign - 1)
new_rs = (len(arr) + filealign - 1) & ~(filealign - 1)
new_pr = (len(out) + filealign - 1) & ~(filealign - 1)
new_img = (new_va + len(arr) + secalign - 1) & ~(secalign - 1)
out[sec_table + nsec * 40: sec_table + nsec * 40 + 40] = struct.pack(
    "<8sIIIIIIHHI", b".cnrng\x00\x00", len(arr), new_va, new_rs, new_pr, 0, 0, 0, 0, 0x40000040)
struct.pack_into("<H", out, e_lfanew + 6, nsec + 1)
struct.pack_into("<I", out, opt_off + 56, new_img)
out += b"\x00" * (new_pr - len(out))
out += arr + b"\x00" * (new_rs - len(arr))

# ---- 5) patch + stub ----
import pefile
pe = pefile.PE(cfg.SRC)
r_patch = pe.get_offset_from_rva(cfg.PATCH_RVA)
r_stub  = pe.get_offset_from_rva(cfg.STUB_RVA)
assert bytes(out[r_patch:r_patch+9]) == bytes.fromhex("48c744242800000000"), "patch点指令不符"
assert bytes(data[r_stub:r_stub+24]) == b"\x00"*24, "stub洞非空"
stub  = b"\x4C\x8D\x15" + struct.pack("<i", new_va - (cfg.STUB_RVA + 7))
stub += b"\x4C\x89\x54\x24\x28"
stub += b"\xE9" + struct.pack("<i", (cfg.PATCH_RVA + 9) - (cfg.STUB_RVA + len(stub) + 5))
assert len(stub) <= 24
out[r_stub:r_stub+len(stub)] = stub
out[r_patch:r_patch+9] = b"\xE9" + struct.pack("<i", cfg.STUB_RVA - (cfg.PATCH_RVA + 5)) + b"\x90"*4

Path(cfg.DST).write_bytes(bytes(out))
print("=" * 60)
print("替换 %d 处 | 字体指针 r13/r12 -> %s | 字符集 %d字/%d对/%dB | 新节 %X"
      % (replaced, FONT_NEW, len(codes), len(pairs), len(arr), new_va))
if too_long: print("超长跳过 %d 条" % len(too_long))
if not_found: print("未找到 %d 条: %s..." % (len(not_found), not_found[0][:50]))
print("长度 %d -> %d | SHA256 %s" % (len(data), len(out), hashlib.sha256(bytes(out)).hexdigest()))
print("写出:", cfg.DST)
