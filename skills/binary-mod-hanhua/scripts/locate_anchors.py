# -*- coding: utf-8 -*-
"""二进制mod汉化·锚点定位器（通用版）
用法: python locate_anchors.py --dll <目标winmm.dll> [--font-names wsegoeui.ttf,segoeuib.ttf]

定位内容(全部按签名+调用链验证, 不依赖固定RVA):
  1. 字体文件名UTF-16串及其代码引用(注意指针可能指向串+N偏移)
  2. 字体加载循环函数 -> 加载器函数
  3. 加载器内 AddFontFromMemoryTTF 调用点与 GlyphRanges 参数写入指令(patch点)
  4. patch点后首个>=24B零洞(stub用)
  5. PE节表空隙(能否+1节) 与 新节RVA
输出一份可直接填进 build_hanhua.py 配置的锚点报告。"""
import argparse, pefile, struct, sys
from capstone import *
sys.stdout.reconfigure(encoding="utf-8")

ap = argparse.ArgumentParser()
ap.add_argument("--dll", required=True)
ap.add_argument("--font-names", default="wsegoeui.ttf,segoeuib.ttf")
A = ap.parse_args()

data = open(A.dll, "rb").read()
pe = pefile.PE(A.dll)
base = pe.OPTIONAL_HEADER.ImageBase
md = Cs(CS_ARCH_X86, CS_MODE_64)

T = None
for s in pe.sections:
    if b'.text' in s.Name:
        T = s
tva, tdata = T.VirtualAddress, T.get_data()
print("== PE: ImageBase %X  .text VA %X VSize %X ==" % (base, tva, T.Misc_VirtualSize))

# 1) 字体名串
names = {}
for nm in A.font_names.split(","):
    i = data.find(nm.encode("utf-16-le"))
    if i != -1:
        names[nm] = pe.get_rva_from_offset(i)
        print("串 %-16s file %06X RVA %06X" % (nm, i, names[nm]))

# 2) 引用(含+N偏移检测)
refs = []
for j in range(len(tdata) - 8):
    b0, b1 = tdata[j], tdata[j+1]
    if (b0, b1) in ((0x48, 0x8D), (0x4C, 0x8D)):
        if (tdata[j+2] & 0xC7) == 0x05:
            rel = struct.unpack_from("<i", tdata, j+3)[0]
            tgt = tva + j + 7 + rel
            for nm, rva in names.items():
                if tgt in (rva, rva + 2):
                    refs.append((tva + j, tgt - rva, nm))
print("== 引用: ")
for r in refs:
    print("  代码RVA %06X -> %s+%d" % (r[0], r[2], r[1]))

# 3) pdata 函数边界
def fn_bounds(rva):
    for s in pe.sections:
        if b'.pdata' in s.Name:
            pd = s.get_data()
            for i in range(0, len(pd), 12):
                beg, end, unw = struct.unpack_from("<III", pd, i)
                if beg <= rva < end:
                    return beg, end
    return None, None

# 4) 从引用点函数(加载循环)追: 被调2次的函数里找含 patch 指令的加载器
ladder_rva = refs[0][0]
b0, b1 = fn_bounds(ladder_rva)
print("== 加载循环: %X-%X" % (b0, b1))
off = pe.get_offset_from_rva(b0)
calls = {}
for insn in md.disasm(data[off:off + (b1 - b0)], base + b0):
    if insn.mnemonic == "call" and insn.op_str.startswith("0x"):
        t = int(insn.op_str, 16) - base
        calls[t] = calls.get(t, 0) + 1
loader = wrapper = patch = None
for t, c in sorted(calls.items()):
    if c < 2 or not (tva <= t < tva + T.Misc_VirtualSize):
        continue
    lb0, lb1 = fn_bounds(t)
    if not lb0:
        continue
    lo = pe.get_offset_from_rva(lb0)
    insns = list(md.disasm(data[lo:lo + (lb1 - lb0)], base + lb0))
    for idx, insn in enumerate(insns):
        if insn.mnemonic == "mov" and insn.op_str == "qword ptr [rsp + 0x28], 0":
            for k in range(idx + 1, min(idx + 10, len(insns))):
                if insns[k].mnemonic == "call":
                    loader, wrapper, patch = t, int(insns[k].op_str, 16) - base, insn.address - base
                    break
            break
    if patch:
        break
print("== 加载器 RVA %s  wrapper RVA %s  patch点 RVA %s" %
      (hex(loader) if loader else "?", hex(wrapper) if wrapper else "?", hex(patch) if patch else "?"))
if patch:
    o = pe.get_offset_from_rva(patch)
    print("   patch字节: %s (需 48c744242800000000)" % data[o:o+9].hex())

# 5) stub洞: patch后首个>=24B全零
stub = None
if patch:
    o0 = pe.get_offset_from_rva(patch)
    run = 0
    for j in range(o0, o0 + 0x100000):
        if data[j] == 0:
            run += 1
            if run >= 24:
                stub = pe.get_rva_from_offset(j - run + 1); break
        else:
            run = 0
print("== stub洞 RVA %s" % (hex(stub) if stub else "无"))

# 6) 节表空隙与新节RVA
e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, e_lfanew + 6)[0]
size_opt = struct.unpack_from("<H", data, e_lfanew + 20)[0]
sec_table = e_lfanew + 24 + size_opt
first_raw = min(s.PointerToRawData for s in pe.sections if s.PointerToRawData > 0)
fa, sa = pe.OPTIONAL_HEADER.FileAlignment, pe.OPTIONAL_HEADER.SectionAlignment
maxva = max(s.VirtualAddress + s.Misc_VirtualSize for s in pe.sections)
new_va = (maxva + sa - 1) & ~(sa - 1)
print("== 节表: n=%d 尾=%X 首raw=%X 加节: %s" %
      (nsec, sec_table + nsec * 40, first_raw,
       "OK" if sec_table + (nsec + 1) * 40 <= first_raw else "不足!"))
print("== 新节RVA %X  FA=%X SA=%X" % (new_va, fa, sa))

# 7) 字体名块的文件偏移(供build重写)
for nm, rva in names.items():
    print("== %s: file %06X (+2偏移处 file %06X)" % (nm, pe.get_offset_from_rva(rva), pe.get_offset_from_rva(rva) + 2))
print("""
== 填配置: R13_OFF/R12_OFF = 常规/粗体指针实际读取的file偏移(注意+N),
   PATCH_RVA / STUB_RVA 如上, 若加载循环引用带+2则常规字体锚点=串file偏移+2。""")
