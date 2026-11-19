---
name: binary-mod-hanhua
description: "二进制mod汉化工具链(实战验证): 对游戏mod的dll做全量中文汉化——锚点定位(签名+调用链)/翻译表等长替换/字体名指针精确重写/ImGui精确字符集字形范围/新增PE节/stub注入。适用于任何带内嵌UI字体库(ImGui等)的mod dll。地铁双游戏RNG配置器实战验证, 可逐字节复现成品。"
version: 1.0.0
author: ZCode 2026-10-25
---

# 二进制 mod 汉化（实战验证工具链）

对不带源码的 mod dll 做中文汉化。核心思想：**改数据前先验证谁在引用它、从哪个偏移读**；
自定义数据放新增 PE 节，绝不写"看起来没人用"的零洞。

## 什么时候用

- mod 是 dll 形态（如 winmm.dll 注入式），UI 文字是内嵌英文字符串
- 无源码、作者没做本地化
- 典型：ImGui 系游戏内菜单/配置器/覆盖层

## 前置

`pip install pefile capstone Pillow`（Python 3.10+）

## 工作流（顺序执行，每步有验证）

### 第1步 定位锚点
```
python scripts/locate_anchors.py --dll 目标.dll
```
输出：字体名串位置与**代码引用偏移（警惕 +2 这种不从串首读的指针）**、
加载循环/加载器/wrapper/patch 点 RVA、stub 洞、节表空隙、新节 RVA。
**读输出时必须人工确认 patch 点字节是 `48c744242800000000`（mov [rsp+0x28],0），
且加载器内调用链合理——签名命中≠语义正确。**

### 第2步 提取字符串做翻译表
从 dll 提取 NUL 结尾 ASCII 串（≥4字符），人工筛 UI 串（排除日志/内部标识/
INI键名/品牌名/按键名）。表格式：`EXTRA = {"English": "中文", ...}`。
**纪律：中文 UTF-8 字节数 ≤ 英文字节数**（等长 NUL 填充，文件长度不变）。
与 INI 节名/键名同串的 UI 项（如 Display/Cheats）一律不翻。

### 第3步 字符集核算
```
python scripts/charset_extract.py --tables 表1.py:EXTRA 表2.py:T
```
字形预算：精确集合（本文 613~709 字/约2080B）。**绝不用整块 0x4E00-0x9FFF**：
多字号×多字重加载的 mod 会把图集撑爆纹理上限（实战崩因之一）。

### 第4步 构建
写 cfg（参考 scripts/cfg_ll.py / cfg_2033.py）：
```python
SRC=原版dll  DST=输出dll  TABLES=[表路径:变量名...](后表覆盖前表)
R13_OFF/R12_OFF=字体指针实际读取的file偏移  PATCH_RVA/STUB_RVA=定位器输出
OVERRIDES=[(偏移,英文,中文)]  # 贴着二进制数据、过不了NUL边界校验的串
```
```
python scripts/build_hanhua.py --config cfg.py
```
流水线内置断言：patch 点原指令、stub 洞全零、字体名块原串内容——任何一条不符立即中止。

### 第5步 实机验证
配合 `game-live-verify` 技能：部署→拉起→F1→截图→看图确认中文渲染。
**不许跳过**：字符串替换成功≠生效（实战教训：替换计数>0 但代码根本不从那里读）。

## 关键原理（打点的根据）

- **GlyphRanges 注入**：ImGui(老布局,int型Oversample)的 `AddFontFromMemoryTTF`
  第6参数=GlyphRanges，在调用方是 `mov qword [rsp+0x28], 0`（9字节）。
  改为 jmp 17字节 stub：`lea r10,[rip+X]` → `mov [rsp+0x28],r10` → `jmp back`。
- **字体名指针陷阱**：加载代码的 lea 可能指向字符串 +N 偏移（实战 r13=串+2 读
  "segoeui.ttf" 而非串首 "wsegoeui.ttf"）。替换必须按**每个指针各自读到的串**验证。
- **新增 PE 节**：节表空隙(≤首节raw)放第 N+1 节头，文件尾按 FileAlignment 对齐追加，
  特性 0x40000040(数据|读)。比数据洞安全——零洞可能是活数据。
- **stub 洞**：patch 点后首个 ≥24B 全零区（.text 尾部 VSize 后的 raw slack 实测可执行）。

## 踩坑档案（全部实战踩过）

1. 替换串首但代码读串+2 → 白干，全"?"。**结论：先反查引用。**
2. 范围数组写进 .rdata 字符串间零洞 → 破坏活数据 → 纹理创建失败闪退。
3. GlyphRanges 参数槽猜成 [rsp+0x30]（真实 [rsp+0x28]）→ 静默无效。
4. 整块 CJK 范围 × 30 档字号 → 图集爆炸。
5. 二进制是重编译变体（散点差异63KB）→ 锚点可能挪位，必须按签名重定位，
   不能假设偏移平移（实战：大部分同位但 wrapper 挪了 0xA000）。
