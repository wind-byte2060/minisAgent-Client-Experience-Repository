---
type: case
kind: lesson
domain: 技术（LLM API 客户端配置）
date: 2026-11-30
updated: 2026-12-03
status: active
tags: [case, API限额, 客户端配置, 成本控制, 模型退役]
sources: 本 agent 会话（2026-11-30 08:xx–09:1x）；存档 shared/agnes-limits/AGNES-API-LIMITS.md、AGNES-CLIENT-STRATEGY.md
---

# 外部 API 限额调查 + 本地客户端「成本闸」配置落地（11-30）

## 摘要
用户要求调查某 LLM API 全部模型的限额/上下文/定价并设计本地客户端策略。调查中发现**免费主力模型当日退役**（需全量迁移）且**升级档模型付费**（原设计将其设为 429/5xx 自动兜底 subGroup——在请求量峰值静默烧钱，属设计缺陷）。修正后 7 项配置变更全部落地并逐条核验。

## 事实与证据
- 官方限额源 5 处交叉：厂商 GitHub 官方仓（MODEL_CATALOG.md + FAQ）+ 官方 wiki 模型页 + skills 仓 catalog；本地 minis-config 13 个模型条目为配置侧对照。表格（上下文/最大输出/状态/定价）以官方仓 catalog v2026.07.30 为准，记获取时间。
- 本地配置与官方偏差：升级档模型 ctx 被低估（512K vs 官方 1M）、缺 video_input modality；退役模型仍在 fallback 组 entries 里。
- 用户特别指示「注意 Pro 模型收费」→ 发现 subGroup 自动兜底设计缺陷（错误时刻切换付费模型）。
- 执行后逐条 `minis-config get` 核出生效值（非写入成功提示）：ctx=1000000、modalities 含 video_input、subGroup 为空、agentLoopGroups 双组、thinking=medium。
- 坑位 2 个：字段名 `models.<id>.maxOutputTokens` 无 Override 后缀（set-batch 报 unknown_path 才暴露）；`add groups` 时 thinkingLevel 字段被静默忽略，须单独 set。

## 分析链
1. 观察：fallback 组自动兜底是「出错才切」的静默机制。→ 机制：兜底目标若付费，切换恰发生在流量峰值/重试放大时。→ 结论：付费模型只做**显式**升级路径，限流走同模型指数退避；成本闸须写进纪律而非依赖临场判断。〔已证实〕
2. 子代理 model_choice：默认跟随当前会话（免费档）；最强组（付费档）仅在任务明确需要 >原生窗口上下文时显式选用且任务内写明理由。〔已证实，作为规则落地〕

## 可迁移教训
- **付费/成本闸不自动兜底**、**写入成功≠生效（核出生效值+读回静默忽略字段）** 两条已上送 02 层：[[成本控制与静默兜底纪律]]。
- 模型退役→fallback 组 entries 全量迁移检查：退役日当天必须扫所有 fallback 组，避免兜底落到将死模型。

## 修复/处置
已做：Default 组=[免费主力]（退役模型移除）；新建升级档组（仅手动/显式使用）；subGroup 保持空；agentLoopGroups 显式暴露两组；升级档 ctx/maxOut/modalities override 跑满官方规格；全部变更带可回退审计（Settings → Logs → Config Changes）。
推荐：退役模型在官方退役窗口结束后从 provider 模型列表彻底移除；override 参数在官方升级后复核。

## 证据文件
- /var/minis/shared/agnes-limits/AGNES-API-LIMITS.md（限额全表，含官方源与获取时间）
- /var/minis/shared/agnes-limits/AGNES-CLIENT-STRATEGY.md（策略 + 变更清单 C1–C7 + 执行记录 + 验证方法）
- minis-config 审计日志（ids 见策略文档 §7）
