# Mod 汉化方法论 · Binary Mod Translation Methodology

针对注入式游戏 mod（如 `winmm.dll`）内嵌英文字符串的二进制汉化方法，以及两个配套 AI 技能。适用于没有源码的 DLL。

## 背景

方法源于一个实际项目的迭代记录：接手半成品汉化补丁后，先后遇到闪退与乱码，最终完成修复并在《地铁2033》与《地铁：最后的曙光》的 RNG 配置器 mod 上实机验证。每条规则都对应一次已经定位的故障。

## 核心方法

详见 `methodology/binary-mod-translation-methodology.md`：

- **修改字符串前先查引用**：字符串偏移彼此关联，先反查交叉引用再修改
- **指针偏移处理**：理解 relocation 表与字符串池的关系
- **无空洞不等于死区**：没有插入空间时新增 PE 节，避免强行覆盖
- **补丁需要验证参数流**：修改后检查参数传递链路，确认输出确实生效
- **精确字符集**：中文显示为问号通常来自字符集选择错误，中文字体依赖特定字符集
- **自动验证闭环**：用脚本启动、探测进程与窗口状态，减少人工试错

## 配套技能

| 技能 | 作用 |
|---|---|
| `skills/binary-mod-hanhua` | 拆包、定位锚点、提取字符集、构建汉化补丁的执行技能，含示例脚本 |
| `skills/game-live-verify` | 游戏实机验证：进程级启动检查（psutil + EnumWindows + IsHungAppWindow + CPU 增量），不依赖截图确认进程是否存活 |

## 重要声明

- 仓库内不包含任何游戏翻译文本（版权归原厂所有）、不包含任何游戏资产或 DLL 二进制文件
- `skills/` 内脚本仅作方法论示例，路径通过参数或环境变量提供（如 `LUMEN_SRC_DLL`）
- 使用本方法论汉化游戏 mod 时，请遵守目标游戏与 mod 的许可协议

## 许可

MITNC-1.0（SPDX：`LicenseRef-MITNC-1.0`，source-available，非 OSI 开源）— 见 [LICENSE](LICENSE)。该许可适用于方法论、文档与脚本，在 MIT 条款基础上排除了 Anthropic, PBC 及其关联方；游戏翻译内容不受本许可覆盖，也未包含在本仓库中。
