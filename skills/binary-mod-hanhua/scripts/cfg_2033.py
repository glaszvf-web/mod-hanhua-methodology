# -*- coding: utf-8 -*-
"""示例配置: 地铁2033 RNG mod 汉化 (验证可复现 winmm_cn_v5.dll
   SHA256 761e47285185aca10c5049504690b286e6ed1185feb91aef42fb1a5adfdc63c6)
路径全部相对本文件, 整个资产包可任意搬移。"""
import os
_HERE = os.path.dirname(os.path.abspath(__file__))
_SNAP = os.path.join(_HERE, "..", "..", "..", "rng_project_snapshot")

SRC = os.environ.get("LUMEN_SRC_DLL", "winmm_original_en.dll")      # 原版dll(工程备份库)
DST = os.path.join(_HERE, "..", "..", "..", "rebuild_test_2033.dll")
TABLES = [
    os.path.join(_SNAP, "table_v3_extra.py") + ":EXTRA",
    os.path.join(_SNAP, "patch_cn2.py") + ":T",
]
FONT_NEW = "simhei.ttf"
R13_OFF = 0x1174F2
R12_OFF = 0x11750A
PATCH_RVA = 0xB4BA1
STUB_RVA  = 0xFB948
OVERRIDES = [
    (0x100A80, "Player cheats unavailable: native profile mismatch.",
               "玩家作弊不可用:原生配置不匹配"),
    (0xFE1B0,  "DLSS is selected in Video settings but the renderer is using another path",
               "视频设置选择了DLSS但渲染器正在使用其他路径"),
]
# v5构建用的固定INI保护带(保证哈希复现; 缺省则自动 ResolutionFix±0x120)
PROTECT = [(0x1166F0, 0x1167C8)]
