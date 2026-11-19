# 上传指引（给执行上传的 AI）

## 1. 仓库信息（建议值）

| 项 | 值 |
|---|---|
| 仓库名 | `mod-hanhua-methodology` |
| 描述（英文） | Systematic methodology for translating embedded English strings inside injection-style game mod DLLs (winmm etc.) — pure binary patching, no source needed. Includes two AI-agent skills. |
| 描述（中文） | 注入式游戏 mod（winmm 等）内嵌字符串的中文汉化系统工程方法论：纯二进制补丁、无需源码，附两个 AI 执行技能。 |
| 可见性 | public |
| 标签 | modding, localization, binary-patching, reverse-engineering, methodology, game-mod |
| 默认分支 | main |

## 2. 脱敏复核（打包方已完成，上传前复核）

- [x] 已剥离 rng_project_snapshot（游戏翻译表 ×2 + winmm 混淆 dll ×2 + 工程快照）——版权物
- [x] 两个 SKILL.md 的 author 已中性化
- [x] 示例脚本本机路径已参数化（环境变量 LUMEN_SRC_DLL）
- [x] 前代 AI 名称已中性化
- [x] `grep -riE "<本机绝对路径>|<私人称谓>|<旧项目代号>" .` 应为 0 命中
- [ ] 复核 `find . -name "*.dll"` 应为空（仓库绝不含二进制 dll）

## 3. 上传步骤

```bash
cd <本目录>
git init -b main
git add -A
git commit -m "Binary mod translation methodology — complete engineering playbook + 2 agent skills"
gh repo create mod-hanhua-methodology --public --source=. --push \
  --description "Binary-patch mod translation methodology with 2 AI-agent skills"
```

无 gh 时用方式 B（先在平台建空仓）：
```bash
git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/mod-hanhua-methodology.git
git push -u origin main
```

## 4. 上传后动作

- 仓库 About 填描述与标签
- 可在 Discussions/README 里补一条免责声明：方法论仅供学习，翻译游戏内容请遵守原厂协议

## 5. 禁止事项

- **禁止提交任何游戏翻译文本表、游戏 dll、游戏资产**（本仓的价值是方法论，不是内容）
- 禁止把具体游戏的实机截图放进来
