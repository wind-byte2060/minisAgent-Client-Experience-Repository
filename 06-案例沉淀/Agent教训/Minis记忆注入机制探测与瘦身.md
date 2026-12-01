---
type: case
kind: lesson
domain: Agent 客户端 / 记忆系统治理
date: 2026-11-30
updated: 2026-11-30
status: active
sources: OpenMinis 源码仓（github.com/OpenMinis/OpenMinis，2026-11-30 克隆于 /tmp/openminis，src/android/.../MemoryRepository.kt）；/var/minis/memory/ 瘦身前后实测体积
tags: [case, memory-system, context-budget, injection, source-code-verification]
---

# Minis 记忆注入机制探测与上下文瘦身（11-30）

## 摘要
用户担心「新开对话框加载全部记忆片段 → 上下文爆炸」。先探测注入机制源码、确认可信后再动手，完成 3 篇日志 + GLOBAL 的瘦身。**核心方法：治理对象由注入常数决定，不是凭感觉；压缩前必备可追溯兜底通道。**

## 事实与证据
- 注入机制（Android 源码 `MemoryRepository.kt`，iOS 同构；2026-11-30 从 OpenMinis 仓克隆通读）：
  - GLOBAL.md：**全文注入，无截断上限**；
  - 日记：最近 **3 个非空文件**（30 天回退窗口），每文件截断**前 200 行**，超出自动附「use memory_get」提示；`memory_write` 新条目 prepend 置顶；
  - 无任何 markdown/特殊标记解析，纯原文拼接（文件名按日期回退匹配、空文件跳过是唯一「被解析」逻辑）；
  - `memory_get` 工具三档硬顶：30KB / 全量 500 行 / 关键词 60 行（±2 行上下文）。
- 爆炸成本结构（实测，11-30）：注入税 ≈ GLOBAL 8KB + 3 篇日记 27KB。日记侧系统已防爆（3×200 行上限）；**真正的无上限部分是 GLOBAL.md**，以及「日志写得像执行报告」的写入口径。
- 瘦身执行（可逆）：备份 `shared/memory-backup/memory-pre-slim-20261130.tar.gz`；11-29 日志 17.8KB/121 行→5.4KB/64 行；11-27 8KB/60 行→2.7KB/37 行；GLOBAL 8KB/56 行→5.6KB/49 行（§6 改指针版，细节指回挂载仓 02/00 层）。
- 压缩原则（验证有效）：决定/结论、用户裁定、踩坑教训全留；commit hash、diff 过程、执行流水账全删（git 历史里有原文）。

## 分析链
1. 观察：怀疑「全量注入 → 爆炸」→ 2. 机制：源码实测发现日记有系统防爆（3 文件×200 行），爆炸风险集中在 GLOBAL 全文无上限 + 日志写入口径 → 3. 结论：治理对象 = GLOBAL 瘦身 + 日志纪律（单条 ≤5 行），**且因机制有硬上限、压缩可逆、有 memory_get 兜底，判定「可以动手」**；若任一环不成立（如压缩破坏解析、无兜底通道）则不动。

## 可迁移教训
- 「上下文/记忆瘦身 = 先探测后治理」方法论 → 已回血 [[长期项目连续性与记忆治理]] 规则 5。
- 平台机制类结论必须源码级探测（常数、解析方式、兜底通道）再定优化方案；文档（/var/minis/docs）没有的细节去 OpenMinis 源码仓查。

## 修复/处置
- 已做：3 篇日志 + GLOBAL 压缩；机制探测结论与日志纪律写入 minis 记忆层当日日志（今后会话自动约束写入口径）。
- 推荐：同法适用于任何「感觉会膨胀」的常驻上下文对象——先读注入/渲染源码定常数，再定治理边界。

## 证据文件
- `/var/minis/shared/memory-backup/memory-pre-slim-20261130.tar.gz`（瘦身前全量备份）
- `/tmp/openminis`（源码克隆，会话内临时，结论已固化进本案例）
- `/var/minis/memory/2026-11-30.md`（当日日志，机制探测条目）
