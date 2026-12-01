---
type: case
date: 2026-12-01
tags: [case, obsidian, ghost-node, 99-附件]
related: [[维护纪律]] §5 幽灵空文件判例、[[LLM系统提示词外部档案]]
status: active
---

# Obsidian 图谱幽灵节点空文件

## 现象
用户反馈：手机 Obsidian 图谱里部分节点「打开什么都没有」。

## 定位（证据链）
1. 仓根出现 5 个 **0 字节 md**：`URL.md` / `link.md` / `links.md` / `spain-trip.md` / `partner.md`，**全部未跟踪**（git 无、远端无）。
2. 文件名与 99-附件第三方快照内的示例文本目标逐一吻合——第三方 prompt 示例文本里以双括号包裹的占位词，原文形如：

   ```text
   [[spain-trip]]  [[partner]]  [[links]]  [[name]]  [[their-name]]
   ```

   分布在 CL4R1T4S 的 `OPUS-5.md` / `Claude-Fable-5.1.md` / `CLAUDE-WEB-APP-FABLE-5.2.md` 等 + `ZAI/ZCode/Prompts.md`（共 82 文件数百处）。
3. 根因：这些 `[[ ]]` 是**prompt 示例文本**（记忆文件示意、变量占位），不是双链。我的「99-附件不进双链图」判例**只约束断链检查脚本，不约束手机 Obsidian 的索引**——手机 Obsidian 把全 vault（含 99-附件 82 个第三方 md）索引进图谱，第三方 `[[ ]]` 显示为未解析链接（幽灵节点）；用户点节点「新建并打开」→ Obsidian 在 vault 根自动生成 0 字节 md。

## 处置
1. 删 5 个空壳（未跟踪物，不进库，误删可经 Minis 回收站恢复）。
2. `.obsidian/graph.json` 设 `hideUnresolved=true`（本机生效）。
3. 判例落 §5（幽灵空文件检查项 + 根因 + 处置三步）。

## 第二轮复发（同日 10:30–10:40，11-27 快照入库后）
1. 新壳带目录、非纯 md：`absolute/path.mp3.md`、`absolute/path.png.md`（GPT-6 Sol/Astra、Devin 示例文本「双括号包裹的 absolute/path.mp3」触发，原文不内化改写），及仓根 `url.md`（phistory 快照 "URL" 文本）；还生成 `.99-附件/` 幽灵 vault（手机侧把该前缀当 vault 名，含 workspace-mobile.json 全套）。用户点壳目录报 "Folder already exists" = 壳已存在再点。
2. 第一轮的 `graph.json hideUnresolved` **对手机侧是零生效**（设备态被 gitignore 排除）；第二轮误推 `*.md`/`*.txt` 全局过滤器，险些把策展层 00–06 全库笔记排掉。
3. 终局处置：app.json `excludedFiles` + `userIgnoreFilters` 双字段同步写作用域受限模式 `99-附件/**`、`.99-附件/**`、`absolute/**`、`sandbox/**`、`reference/**`、`*.mp3`；新建 `99-附件/tools/ghost_shell_sweep.py` 穷尽扫描（自动读双过滤字段推导名单，命中模式的 `--clean`，未命中的列人工审查区）；判例泛化规则落 [[维护纪律]] §5。手机 pull 前一切修复对手机侧无效——生效验证 = pull 后重开图谱确认第三方节点消失且策展层节点仍在。

## 边界与局限
- `graph.json` 被 .gitignore **有意**排除（设备个性化，防多设备互覆盖）→「隐藏未解析链接」开关**传不到手机**，手机需手动关一次（图谱设置 → 显示未解析链接 关）；根治走 app.json 双过滤字段（git 跟踪，push 即达手机）。
- 第三方 `[[ ]]` 原文**不脱改**：改 = 内化第三方素材（违反维护纪律 §1 红线 6 + 快照失真），只在图谱层过滤。
- 断链检查脚本作用域限定 00–06+templates+根文档（09-30 判例），与此互补：脚本管「我查」，图谱过滤管「Obsidian 画」。

## 可迁移教训
- 「纪律只约束了自己的工具，没约束对方的工具」——库内判例（不进双链图）与终端工具（Obsidian 全量索引）必须对齐，判例落地要写明**作用对象**（脚本/图谱/gitignore 各管什么）。
- 第三方素材（含其内嵌 markdown 语法）入 99-附件时，凡可能含 `[[ ]]`/特殊语法的，预先提示终端工具侧的过滤配置（图谱隐藏未解析链接），防幽灵节点自动生成空壳。

## 关联
- 证据源：[[LLM系统提示词外部档案]] 快照（触发面：82 个第三方 md 全进图谱索引）
- 纪律：[[维护纪律]] §5 幽灵节点判例
