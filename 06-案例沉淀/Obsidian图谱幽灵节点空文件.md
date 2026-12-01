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

## 第三轮整体排查（同日 11:00，定版"源头掐断制"）
1. 用户报告壳继续增多（image.png、home/ubuntu/…、.default、.html、.csv、"网络协议"类名字）——根因确认：前两轮在**追壳目录补黑名单**，而第三方文本里带斜杠的 `[[ ]]` 示例是**无穷集合**，点一个长一棵目录树，黑名单永远追不完。
2. 全库 556 个 `[[ ]]` 普查：未解析标签 24 个，**全部来自 99-附件第三方文本**（`name`×20、`their-name`、`partner`、`"example.com"`、坐标数组、`reply_to:<id>`、`"accept-charset"` 等）+ templates 故意占位 `xxx`；**策展层 00–06 零真断链**（普查正则对「路径\|别名」式转义竖线链接的 6 个误报已人工核实目标文件全存在——库内文档禁止用裸双括号引用第三方示例名）。
3. 定版三层方案（判例见 [[维护纪律]] §5）：① 源头层 app.json `userIgnoreFilters=["99-附件/**"]` 单条整树排除（撤掉 7 条子目录黑名单与 `excludedFiles`——后者连全文搜索一起排掉，伤证据层）；② 设备态层 graph.json `hideUnresolved=true` 幂等；③ 清扫层 `ghost_shell_sweep.py` v2 重写为**顶层白名单制**（库纪律"改即 commit"⇒ 顶层凡 git 未跟踪 = 幽灵，9 个顶层幽灵一次清光，无黑名单可维护）。
4. 脚本 bug 判例：v2 初版 `git ls-files` 输出解析对 CJK 目录名（core.quotepath 八进制转义）错判 00–06 为未跟踪——`--clean` 若被触发会误删全库；改 `ls-files -z` + NUL 分隔后修正，dry-run 先行是这类判定型脚本的保命线。

## 第四轮：审计判第三轮双错，定版官方文档化机制（同日 11:45）
1. 全面审计（外部）取证官方 `Settings.md` 原文：**Excluded files 同时隐藏 Search / Graph View / Unlinked Mentions**，而 `userIgnoreFilters` 即该功能存储字段——第三轮"撤 excludedFiles 保搜索"是概念错误（同字段两种写法）；且 `99-附件/**` 的 glob 语义在 obsidian-help 官方仓无文档化，未验证语义不能作为修复依据。
2. 第四轮定版全走**官方文档化旋钮**：壳源主闸门 = 图谱 "Existing files only"（hideUnresolved，未解析节点=壳出生点，直接掐死）；图谱层 = Search files 填 `path:-"99-附件"`（官方 Changelog 同型示例）撤出第三方节点但搜索层 100% 保留；**app.json 撤除 userIgnoreFilters**；`sweep.py` 升级 **v3 fail-closed**（五道熔断 F1-F5 + CLEAN/REVIEW/NESTED 三级分类，含内容的未跟踪文件只报告不自动移动，--clean 必须显式 --yes）。
3. 测试矩阵全过：非 git 目录 F1 拒、传子目录 F2 拒、空仓 F4 拒、嵌套 0 字节只报告、REVIEW 含真实内容不动、clean 只清全空壳并写恢复清单。
4. 审计的缺口补判：`path:` 过滤只挡**有实体文件**的节点，挡不住未解析壳——所以 "Existing files only" 是主闸门，graph filter 只是图层辅助，两者缺一不可。
5. 手机端四步标准作业（§5 判例）：手动删壳 → pull → 图谱设置手动两项 → 重开验收；git pull 不删手机已有壳。
6. **手机侧验收闭环（同日 13:0x，用户确认，第四轮定版交付销账）**：三信号全中——① 附件节点+关系线消失（含空壳）= graph filter `path:-"99-附件"` + "Existing files only" 生效；② **全文搜索仍在**（99-附件可搜）= 撤 userIgnoreFilters 达成搜索层证据保全；③ **00–06 策展节点仍在** = 图谱主结构零误伤。三者对照边界判定：消失的都在"图谱显示层"（设计目标），数据层（文件/搜索/正文双链）完好——证实未误触发 Excluded files。第四轮在手机上实测闭环。

## 边界与局限
- `graph.json` 被 .gitignore **有意**排除（设备个性化，防多设备互覆盖）→「隐藏未解析链接」开关**传不到手机**，手机需手动开一次（图谱设置 → 只存在文件 / Existing files only）；**app.json 配置层已被第四轮撤净**（userIgnoreFilters 判废弃，官方确认其=Excluded files、联动搜索层，且 `**` 语义无官方文档化）——第三轮"根治走 app.json 双过滤字段"判 superseded，根治改走官方文档化旋钮（图谱 existing-files-only + graph filter `path:-"99-附件"`，手机手动设置）。
- 第三方 `[[ ]]` 原文**不脱改**：改 = 内化第三方素材（违反维护纪律 §1 红线 6 + 快照失真），只在图谱层过滤。
- 断链检查脚本作用域限定 00–06+templates+根文档（09-30 判例），与此互补：脚本管「我查」，图谱过滤管「Obsidian 画」。

## 可迁移教训
- 「纪律只约束了自己的工具，没约束对方的工具」——库内判例（不进双链图）与终端工具（Obsidian 全量索引）必须对齐，判例落地要写明**作用对象**（脚本/图谱/gitignore 各管什么）。
- 第三方素材（含其内嵌 markdown 语法）入 99-附件时，凡可能含 `[[ ]]`/特殊语法的，预先提示终端工具侧的过滤配置（图谱隐藏未解析链接），防幽灵节点自动生成空壳。
- **配置修复先取证官方语义再下方案（第四轮）**：对第三方工具的配置字段，先查官方仓原文（obsidian-help raw master 可 curl、API 常被限流）确认"该字段到底联动哪些功能"，再选修复旋钮；**未文档化的语义 = 风险项，不是修复依据**——`99-附件/**` 的 glob 行为无官方说明时，不能作为"整树排除已生效"的交付声明。
- **同族字段全量核对（第四轮）**：修一个配置字段前，列出所有同义/近义变体（`userIgnoreFilters` vs `excludedFiles` 是同一字段两种写法），逐个核对官方定义；只看到名字相似就下结论会得出"撤 A 保留 B = 撤干净"这类自相矛盾的推理。
- **判定型清理脚本 fail-closed（第四轮）**：读外部状态做判定再执行破坏性动作的脚本，判定不可信（git 状态/命令/磁盘对不上）一律拒绝动作；误删 ≫ 漏删，"未跟踪"≠"无主"（可能含未 commit 草稿）——详见 02 层 `判定型脚本的fail-closed纪律`。

## 关联
- 证据源：[[LLM系统提示词外部档案]] 快照（触发面：82 个第三方 md 全进图谱索引）
- 纪律：[[维护纪律]] §5 幽灵节点判例（第四轮定版）、[[判定型脚本的fail-closed纪律]]（02 层，sweep v3 五道熔断的上位方法）
