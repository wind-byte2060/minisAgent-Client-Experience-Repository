---
type: case
kind: lesson
domain: 多Agent编排 / 外部扫描落库验收
date: 2026-12-05
updated: 2026-12-05
sources: 本会话两路子代理报告（shared/ext-gap-scan-20261205.md + -retry.md）；主 Agent 独立复核（curl 4 篇 arXiv 标题 + pdftotext 验 OpenAI PDF）；验收踩坑现场（ad-hoc 断链脚本误报 48 broken / 误假设 libmeta.json files 为字符串列表报 MISSING）；官方 99-附件/tools/libmeta_build.py
status: active
tags: [case, multi-agent, acceptance, ad-hoc-script, generated-artifact, structure-assumption]
---

# 派子代理扫描落库时主 Agent 验收误造 ad-hoc 断链判据且误假设生成物结构

## 摘要
12-05「1+3」任务：派 2 路子代理（新一轮外部缺口扫描 + 重试 11-30 四失败源）→ 主 Agent 按承重断言复核纪律独立 curl 复核全过 → 落库 03 新 2 参照系 + 02 补 2 段 → 验收。验收环节踩两个坑，都被当权威信号差点带偏：① 库内已有官方 `libmeta_build.py`（断链权威口径），我却**另造 ad-hoc 断链脚本**，扫出「48 broken」引发焦虑，实为脚本对空格路径/占位符/子目录的假阳性，官方脚本其实 `broken=0`；② 查 `libmeta.json` 新文件是否登记时，我**假设 `files` 键是字符串列表**、用 `n in f` 查，实际是 dict 列表（键 path/layer/out_links），报出假 MISSING，实际两条新文件都在。两个假信号的共性根因：验收/查询时跳过「认准权威载体 + 探清结构形态」直接凭手感快进。

## 事实与证据（2026-12-05，独立验收，非采信子代理原话）
1. **正面：承重断言独立复核全部通过**（12-03 立的 [[多Agent编排纪律]] 规则 8 本日**正面执行**）：4 篇 arXiv `2611.03555 / 2612.05593 / 2612.01503 / 2612.04831` 逐一 curl，`<title>` 标签与子代理初报逐字吻合（DC-Bench / LongMemOS / PvP / MCP Tool Poisoning），HTTP 全 200；llama.cpp / vllm 200，NeMo-Guardrails 仓存（坐实 leondz→NVIDIA 迁移说法）；OWASP 2026 双页 200；OpenAI《Practical Guide》PDF 直接打子代理给的 Wayback 快照 URL，`pdftotext` 抽出 2171 行正文（标题+目录全对），坐实官方原件。规则 8 从 12-03 的「差点没复核就漏」变成「复核后才放行」，闭环成立。
2. **坑①（假断链告警）**：我写了一段 ad-hoc Python 扫全库 `[[...]]`，报 48 broken。逐条看，48 里全是既有噪音——`06-案例索引` 的 `[[ ]]` 占位、`templates/` 的 `xxx` 占位、`04-任务工作流/G.O.A.L. 执行方法`（带空格路径，脚本 `split('/')[-1]` 取 basename 对空格/子路径处理不对 → 误报）、`Agnes3.0...` 子路径等。跑仓内官方 `99-附件/tools/libmeta_build.py` 出 `libmeta.json written: 109 files, broken=0 unique`。**结论：ad-hoc 脚本缺围栏感知 + 空格/子路径处理，48 全假阳性；官方工具才是权威口径。**
3. **坑②（假 MISSING）**：核对新文件是否进 `libmeta.json` 时，我第一版写成 `for f in d['files']: if n in f`——`d['files']` 是 **list[dict]**（每元素键 path/layer/type/out_links/in_links），`n in f` 实际只对 dict 的 key 做字符串 in → 新文件全报 MISSING。直接看 files 值，`03-领域规则/Agent安全外部参照系.md`、`本地LLM部署外部参照系.md` 两条 dict 确在，out_links 解析完整。**结论：读生成物前没探其 schema 就假设成字符串列表。**

## 分析链
观察：验收两环节各出一个假信号（48 broken / 新文件 MISSING），都差点被当成真问题。 → 机制：两个假信号同源——**验收/查询任务凭手感跳过了两件事**：一是「认准仓内既有官方工具」（我另造了 ad-hoc 断链脚本 = 官方 libmeta 的**并排第二个判据**，且这个 ad-hoc 版没做围栏感知/空格处理，天然更易误报，正是 [[单一事实来源纪律]] 规则 1「并排维护=漂移倒计时」的验收面翻版）；二是「探清既有生成物的数据结构形态」（假设 libmeta files 是字符串列表，实际 dict 列表）。 → 结论：验收/查询前先把两件事做掉——① 有官方工具就用官方工具，确需临时脚本先跑小样本误报基线再全量；② 读生成物先 `print(type, 前几条)` 探 schema 再写判定，不默认它是我以为的形态。

## 可迁移教训
- **主回血 → [[单一事实来源纪律]] 新增规则 8**（验收/判定走仓内既有官方工具，不并排造第二个 ad-hoc 判据；确需 ad-hoc 先跑误报基线；读官方生成物先探结构形态，别假设 list[str] vs list[dict]）。
- **次回血 → [[假设显式化]] 规则 6 补判例**：「数据/生成物的结构形态」也是**拓扑类假设**（同 12-05 仓/目录/授权那一型的同族），错了不重写 git 历史、代价轻，但会产出假 MISSING/假告警——读生成物/数据结构前先探再判，不默认。
- **记一笔（不改 02）**：[[多Agent编排纪律]] 规则 8（承重断言主 Agent 独立复核）本日 4 源全过=正面执行有效，作为该规则的第二个实例（12-03 是"复核才发现子代理看错位置"，12-05 是"复核坐实子代理报的源真实可达"），无需改 02 条文，仅留实例。

## 修复/处置
- 已修：a9096e0 落库验收改走官方 `libmeta_build.py`（broken=0，109 文件）+ 手工核 dict 值确认两条新文件在 → 两个假信号都化解，误报 0 进 commit。
- 回血：02 单一事实来源纪律 规则 8（新）+ 02 假设显式化 规则 6 判例 + 双索引（02 索引单一事实来源行 / 06 案例索引 Agent 教训表）+ 各文件 updated 推 12-05。

## 证据文件
- 两路子代理报告：`/var/minis/shared/ext-gap-scan-20261205.md`（7 条）+ `-retry.md`（4 源结局）
- 独立复核：`curl arxiv.org/abs/<4 篇>` 标题逐字吻合；`curl web.archive.org/…/a-practical-guide…pdf` + `pdftotext` 2171 行
- 假信号①现场：ad-hoc 断链脚本输出 48 vs 官方 `libmeta_build.py` 输出 `broken=0 unique`
- 假信号②现场：`libmeta.json` 的 `files` 键 `type: list, 元素为 dict`（键 path/layer/out_links）
- 落库 commit：a9096e0（已快推，远端 head 核对一致）
