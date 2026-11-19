---
name: game-live-verify
description: "游戏实机自动验证闭环: Steam协议拉起游戏→轮询mod日志判崩稳→窗口前置→SendInput注入按键→截屏取证→结束进程。用于验证mod部署后游戏不闪退、菜单正常、文字渲染正确，替代人肉测试。双地铁游戏实战验证。"
version: 1.0.0
author: ZCode 2026-10-25
---

# 游戏实机自动验证闭环

mod/dll 改完后的标准验收：自己拉起游戏、自己按键、自己截图、自己判崩，
**不让人当测试员**（实战教训：让用户试 → 闪退 → 信任成本极高）。

## 什么时候用

- 修改了游戏目录下的 dll/配置/补丁，需要验证"不崩+功能正常+渲染正确"
- 验收标准能落在**日志文本**或**屏幕截图**上的都适用

## 前置

`pip install Pillow`；Steam 客户端在运行；游戏本体已装。

## 用法

```
python scripts/selftest_game.py \
  --game-dir "E:\\SteamLibrary\\steamapps\\common\\Metro 2033 Redux" \
  --appid 286690 \
  --deploy E:\\build\\winmm_cn_v5.dll \
  --log Metro2033AdvancedConfigurator.log \
  --font C:\\Windows\\Fonts\\simhei.ttf \
  --menu-key 0x70 --shot shot.png
```

退出码 0=菜单打开+截图成功。截图用视觉模型逐字验收（Read图片会走CDN，
用 analyze_image 类工具看图）。

## 原理与坑（全部实战踩过）

1. **直启 exe 无效**（Steam校验秒退且无日志）→ 必须 `steam://rungameid/<appid>`。
   appid 从 `appmanifest_*.acf` 里查。
2. **mod 启动会截断重写日志** → 轮询时发现文件 size < 基线要把基线归零读全文，
   否则永远读到空切片误判超时。
3. **焦点保护**：mod 的菜单键只在游戏前台生效。先发一次 ALT(0x12) 解前台锁，
   再 SetForegroundWindow（按 PID 枚举窗口，不依赖窗口标题——双地铁窗口都叫
   "Metro Redux"）。
4. **SendKeys 不可靠**，用 ctypes SendInput 发 VK 码（游戏读 GetAsyncKeyState）。
5. tasklist 输出是 GBK，解码用 `errors="replace"`。
6. 判崩看三处：进程消失 / mod日志 "Exception observed" / Windows事件日志
   (Application Error, 模块+偏移→反汇编直接定位现场)。
7. 结束务必 taskkill，别留游戏进程在用户桌面上。
