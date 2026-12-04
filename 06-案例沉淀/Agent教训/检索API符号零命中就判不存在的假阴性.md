---
type: case
kind: lesson
domain: 检索 / 事实核验
date: 2026-12-04
updated: 2026-12-04
status: active
tags: [case, false-negative, search-channel, api-existence, alternative-explanation, multi-channel]
sources: LMD API 实证核查线（GitHub code search 24+ API + git 协议 ls-tree/ls-remote；MS Learn 全站 404 被墙）；剔除的幻觉 API 清单（OB_TRACE_HANDLE_CLOSE 等 0 命中项）；/var/minis/workspace/driver-report/
---

# 检索 API/符号 0 命中就判"不存在"：假阴性高危

## 摘要

LMD 内核驱动骨架做 API 实证核查（硬纪律：不确定 API 名必须联网核查、不虚构），单靠 GitHub code search。多次踩 0 命中陷阱：① 官方文档（MS Learn）全站 404 / 被墙，code search 唯一可用渠道；② 参数名/标识符猜错时**换个词就 0 命中**，差点据此下"该 API 不存在"；③ API 限流时 code search 不可用，被迫切 **git 协议**（ls-tree / ls-remote）核仓结构。核心认知：**检索 0 命中（"该通道没搜到"）≠ 不存在（"这个符号没有"）**——0 命中可能是检索词/参数名错、搜索范围窄（只搜定义没搜调用样例）、渠道被墙或限流、拼写差异。下"不存在"结论前须**换 ≥2 独立通道复核**，全 0 也只是"多通道未找到"（提升可信度），非"确认不存在"。可迁移：事实导向推理链"先做替代解释"在检索场景的判例。

## 事实与证据

- 官方文档渠道不可用：MS Learn / Learn API 文档 URL 全部 404（区域屏蔽）→ 事实核验被迫单渠道（GitHub code search）。
- 参数名 0 命中陷阱：某 API 按猜测的回调参数名搜 0 命中，险些判"API 不存在"；换正确参数名 / 改搜调用样例后命中。**0 命中的常见根因=检索词（参数名）错，非符号不存在**。
- 限流切通道：GitHub code search / API rate limit 时，改用 git 协议 `git ls-remote`（核远端分支/头）+ `git ls-tree`（核仓内文件结构，不占 API 配额）——**同一"符号存不存在"问题，检索通道可互换**（code search ↔ git 协议 ↔ raw HTML），任一渠道挂都不必放弃核验。
- 命中判据：code search ≥15 结果（跨多文件）视为"存在且被广泛使用"；1–2 结果须人工看上下文；**0 结果先做替代解释，不许直接写"不存在"**。
- 剔除的幻觉（保留记录防复发）：`OB_TRACE_HANDLE_CLOSE` 0 命中判虚构（实为检索词问题）；`LmdTraceCallback(POB_TRACE_INFO)`、`RtlAllocateAndInitializeBitmap`、`ZwReadValueKey`、`KeExpandSafeModeCheck`、`ExCreateWait`、`ExRegisterNotificationDriverCallback` 等凭记忆写、核验后 0 命中/走样的 API 已删或替换为真实符号（`OB_OPERATION_HANDLE_CREATE`/`OB_OPERATION_HANDLE_CLOSE`/`OB_FLT_REGISTRATION_VERSION` 等命中确认）。

## 分析链

1. **"没搜到"与"不存在"是两件事**：检索 0 命中是**检索侧证据**（该通道、该词、该范围没命中）；"符号不存在"是**结论侧主张**。中间隔着"替代解释"（词错 / 范围窄 / 渠道墙 / 限流 / 拼写）——跳过替代解释直接写"不存在"= 把检索证据误读成结论（对应 [[事实导向推理链]]"事实→主张"最易跳步一环）。
2. **换通道比换关键词更有效**：code search 挂了（限流/墙），换 git 协议 ls-tree/ls-remote 能核到"仓里到底有没有这个文件/符号"——**结论要跨独立通道交叉，单通道 0 命中不承重**。
3. **否定式断言最吃检索**："X 不存在"比"X 存在"更依赖查对位置（查错位置就假阴性，本次 `OB_TRACE_HANDLE_CLOSE` 与 12-03 D3FEND/Sigma 子代理查错位置同构）；找到 1 处正证=存在（官方/独立验证档），多通道 0 命中="多通道未找到"（仍非确认，封顶可信度）。
4. **留剔除记录防复发**：幻觉 API 名单（删/换的符号 + 命中确认的真符号）写进 05 档案，下轮同一驱动/同类符号直接比对，不重踩。

## 可迁移教训

- 回血 [[事实导向推理链]] 规则 3（先做替代解释）补检索面判例：**检索 0 命中（单通道没搜到）≠ 不存在（主张）——下"API/符号/字段不存在"结论前，先列替代解释（检索词/参数名错、搜索范围窄=只搜定义没搜调用样例、渠道被墙或限流、拼写差异），换 ≥2 独立通道（code search ↔ git 协议 ls-tree/ls-remote ↔ raw/HTML）复核**；找到 1 处正证=存在（官方/独立验证档），全通道 0 命中的声明强度封顶"多通道未找到"非"确认不存在"，且须记"已查哪些通道"。否定式断言（X 不存在）最依赖查对位置，假阴性高危优先复核。

## 修复/处置

- 已做：LMD API 核查全部 24+ 符号走 code search + git 协议双通道；幻觉 API 剔除名单落 05 LMD 档案（防复发）；报告标注"设计骨架、API 经实证核查、未经 WDK 实编译"。
- 遗留：被墙渠道（MS Learn）长期不可用时，code search + git 协议 = 唯一双通道；若符号在 GitHub 无广泛使用（冷门 API），命中数会 <15，须放宽判据并降级声明（"仅 N 处使用"而非"广泛存在"）。

## 证据文件

- /var/minis/workspace/driver-report/LMD-Windows内核驱动移植设计说明.md（API 核查结论）
- /var/minis/workspace/driver-report/lmd-skeleton/（骨架内符号实证）
- 关联档案：[[LMD-Windows内核驱动移植]]（剔除幻觉 API 名单）
