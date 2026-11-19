# -*- coding: utf-8 -*-
"""示例配置: 最后的曙光 RNG mod 汉化 (验证可复现 winmm_ll_v1.dll
   SHA256 e882df5c83e654f274136c103a05557c614b18d9224e72cf90774e7803884d0f)
路径全部相对本文件, 整个资产包可任意搬移。"""
import os
_HERE = os.path.dirname(os.path.abspath(__file__))
_SNAP = os.path.join(_HERE, "..", "..", "..", "rng_project_snapshot")

SRC = os.environ.get("LUMEN_SRC_DLL", "winmm_ll_original_en.dll")   # 原版dll(工程备份库)
DST = os.path.join(_HERE, "..", "..", "..", "rebuild_test_ll.dll")
TABLES = [
    os.path.join(_SNAP, "table_v3_extra.py") + ":EXTRA",
    os.path.join(_SNAP, "table_ll_extra.py") + ":EXTRA_LL",
    os.path.join(_SNAP, "patch_cn2.py") + ":T",
]
FONT_NEW = "simhei.ttf"
R13_OFF = 0x117502        # 常规字体指针(串+2处)
R12_OFF = 0x11751A        # 粗体指针(串首)
PATCH_RVA = 0xB4BA1       # mov qword [rsp+0x28],0 (GlyphRanges参数)
STUB_RVA  = 0xFB948       # .text >=24B 零洞
OVERRIDES = [
    (0x100A80, "Player cheats unavailable: native profile mismatch.",
               "玩家作弊不可用:原生配置不匹配"),
    (0xFE1B0,  "DLSS is selected in Video settings but the renderer is using another path",
               "视频设置选择了DLSS但渲染器正在使用其他路径"),
]
