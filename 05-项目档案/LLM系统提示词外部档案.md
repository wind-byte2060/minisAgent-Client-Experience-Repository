---
type: project
phase: 探索
updated: 2026-12-01
sources: GitHub elder-plinius/CL4R1T4S（head 93a5847，2026-12-01 浅克隆，AGPL-3.0）；phistory.cc（manifest 内嵌 + 1985 版本索引 + 15 agent 最新版全文，2026-12-01 抓取）
status: active
tags: [project, llm, agent, system-prompt, external-archive]
---

# LLM 系统提示词外部档案

两个外部活档案的本地快照：各家 LLM / Agent 客户端的**系统提示词与工具定义**全文。定位（2026-12-01 用户裁定）：**借鉴源，不是对照基准**——LLM 行业现阶段都在探索期，这些外部物反映「各家当前的设计选择」，不是权威答案。用途：本地 LLM/Agent 项目（[[本地大模型工作站部署]] / [[本地恶意软件逆向Agent]]）设计时借鉴，每条落地前过本地工程约束。

## 来源与合规（判读前提，先读）

| 源 | 性质 | 信息源分级 | 许可证 | 获取时间 |
|---|---|---|---|---|
| CL4R1T4S（elder-plinius） | leak/extract，部分官方披露 | 独立社区归档（厂商素材） | AGPL-3.0 | 2026-12-01 |
| phistory.cc | 社区活档案，自动快照 + diff | 独立社区 | 未见 LICENSE | 2026-12-01 |

**两源均非厂商官方渠道**。引用其结论时：声明强度封顶于「社区归档口径」，不得表述为「厂商官方设计意图」；带获取时间戳（→ [[信息源分级与核验]]、[[可信度分层]]）。本库 LICENSE 限定：仅本地非商用研究，不得进训练/RAG。

## 内容清单（证据，非规则）

**CL4R1T4S**（`99-附件/源材料快照-2026-12-01/CL4R1T4S/repo/`，82 文件 8.2MB）：
26 家厂商/产品目录。体量前五：ANTHROPIC 4.5MB（17 件，含 Claude Code/Fable/Opus 各代 + 工具定义）、OPENAI 2.6MB（18 件，含 Codex_Desktop 5.6-Sol/GPT-6 提示词+工具 JSON）、ZAI 384KB、XAI 58KB、DEVIN 84KB。含 4 组工具定义 JSON：`OPENAI/Codex_Desktop/*_Tools.json`、`ZAI/ZCode/Tools.json`、`WINDSURF/Windsurf_Tools.md`、`CURSOR/Cursor_Tools.md`。

**phistory.cc**（`.../phistory/`）：
- `manifest.json`（4.2MB）：15 agent × 24 variant，逐版本序列 + prompt/trace fingerprint + 逐版 diff 行数 + change level + zh-CN 翻译索引
- `phistory-index.json`（912KB）：全部 **1985 个版本快照**的 agent/version/variant/model/发布时间/捕获时间/全文 URL 派生索引
- `latest-fulltext/`（24 文件 1.5MB）：15 个 agent 各 variant **最新版**提示词全文
- 覆盖 agent：claude-code、codex、dsh、antigravity、claude-tag、grokbot、grok、kimi-code、mimo、openclaw、hermes、kimi、opencode、pi、omp

## 现实约束

- **活档案不追更**：快照是 2026-12-01 横截面；两源持续更新，本次引用须带时间戳，跨日后结论可能失效（不删除、不写死）。
- **抓取坑**：phistory 全文须带浏览器 UA / 用 curl（Python urllib 默认 UA → 403）；manifest 嵌在首页 HTML `<script id="manifest">` 内，无独立 manifest.json（站点 404）。详见 [[LLM系统设计外部借鉴源]] 的抓取方法段。

## 校准记录（2026-12-03 联网外部校准）
- **CL4R1T4S**：远端 head 仍 `93a5847`（2026-11-09 停推），本地快照零漂移，两源结论维持原判定。
- **phistory.cc**：⚠ 快照 1985 版后新增 **11 版**（总 1985→1996，15 agent / 24 variant 数不变；claude-code/grok/antigravity/omp/openclaw 有新版）。本档案 12-01 的「最新版全文」已非最新——引用演进结论前须现抓 manifest（→ [[LLM系统设计外部借鉴源]] 校准记录段同址）。
- 复核口径：2026-12-03 子代理初报 + 主 Agent 独立复核（GitHub API / phistory.cc 首页 / git ls-remote），仅记事实，快照文件未动。

## 状态与下一步

探索期。待用户驱动：① 本地项目设计时需要借鉴某家 Agent 的提示词/工具写法时，按 03 层方法定向调取（不全量加载），每条过本地工程约束；② 发现可迁移的设计模式/控制结构 → 抽 02/03，本档案只留证据。

## 相关案例/规则

- 使用方法（领域增量）：[[LLM系统设计外部借鉴源]]（03 层，借鉴方法与源清单）
- 使用纪律（通用回血）：[[外部参照系引用纪律]]（02 层）
- 架构方法：[[LLM系统架构模式选型]]（02 层；两档案是其「各家当前设计选择」的实例库，非权威基准）
- 来源/合规标注：[[信息源分级与核验]]、[[可信度分层]]
- 快照结构：`99-附件/源材料快照-2026-12-01/`（含 README + 全量清单 `_清单.txt`）
